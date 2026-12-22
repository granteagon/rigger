"""Review only selected, currently readable observations. No discovery or activation."""
from collections import defaultdict

from blueprint import fingerprint, valid_provider
from inspection import binding, run_view
import knowledge
from setup import manifest
from task import directory, publish, read, require, text
from workspace import bindings, current, fields, identifier, mapping, strings


def validate_catalog(catalog):
    fields(catalog, [], ["skills", "blueprints", "capabilities"])
    for key in ("blueprints", "capabilities"):
        names = catalog.get(key, [])
        require(strings(names) and all(map(identifier, names)), "invalid catalog selection")
    skills = catalog.get("skills", {})
    require(isinstance(skills, dict), "invalid skills catalog")
    for key, item in skills.items():
        fields(item, ["role", "version", "checks"], ["requires", "description", "rehearsal"])
        needs = item.get("requires", [])
        require(valid_provider(key) and identifier(item["role"]) and text(item["version"])
                and strings(item["checks"]) and all(map(identifier, item["checks"]))
                and strings(needs) and all(map(identifier, needs)), "invalid skill entry")


def reader_spec(spec, reader):
    """Limit matching and rehearsal to the reader's own workflow and Blueprint."""
    if reader is None:
        return spec
    flow = spec["workflows"][reader]
    factory = flow["factory"]
    pin = spec.get("blueprints", {}).get(factory)
    visible = pin and pin["manifest"]["workflow"]["id"] == reader
    return {"workflows": {reader: flow}, "factories": {factory: spec["factories"][factory]},
            "specialists": bindings(spec, flow), "blueprints": {factory: pin} if visible else {}}


def scope(base, packet, *, reader=None):
    fields(packet, ["runs"], ["catalog"])
    selection = mapping(packet["runs"])
    require(reader is None or set(selection) == {reader}, "select only the authorized workflow")
    require(selection and all(strings(keys) and keys for keys in selection.values()),
            "select runs by their authorized workflow")
    keys = [key for runs in selection.values() for key in runs]
    require(len(keys) <= 100 and len(set(keys)) == len(keys), "select at most 100 distinct runs")
    catalog = packet.get("catalog", {})
    validate_catalog(catalog)
    rev, spec = current(base)
    latest, _ = knowledge.journal(base)
    rows, readers, excluded = {}, {}, []
    for name, keys in selection.items():
        view = knowledge.recall(spec, latest, name)
        readers[name] = view
        rows[name] = []
        for key in sorted(keys):
            try:
                row = run_view(base, key, name, spec, view, restricted=reader is not None)
            except (ValueError, OSError, TypeError, KeyError, AttributeError):
                exclusion = {"reason": "unavailable to this reader or incomplete"}
                if reader is None:
                    exclusion["run"] = key
                excluded.append(exclusion)
                continue
            rows[name].append(row)
    report = {"workspace": base.name, "revision": rev, "window": "Only the selected runs",
              "included": {k: [r["run"] for r in v] for k, v in rows.items()}, "excluded": excluded,
              "skills": sorted(catalog.get("skills", {})), "blueprints": catalog.get("blueprints", []),
              "limits": "No external search, execution, installation or workspace changes."}
    if reader is not None:
        report["reader"] = reader
        report["scope"] = fingerprint([report, packet, readers, rows])
    else:
        report["scope"] = fingerprint([report, packet, spec, readers, rows])
    return report, reader_spec(spec, reader), readers, rows


def alternatives(catalog, role, check, original):
    options = []
    for key, item in sorted(catalog.get("skills", {}).items()):
        if key == original or item["role"] != role or check not in item["checks"]:
            continue
        options.append({"kind": "skill", "id": key, "version": item["version"],
                        "fit": f"Reviews {check} as {role}.",
                        "missing": sorted(set(item.get("requires", [])) - set(catalog.get("capabilities", []))),
                        "risk": "May change wording outside the failed check. Compare a control."})
    return options


def starters(spec, name, job, catalog):
    options = []
    flow = spec["workflows"][name]
    for key in catalog.get("blueprints", []):
        plan = manifest(key)
        if (job not in (plan["id"], plan["workflow"]["id"]) or plan["id"] in spec.get("blueprints", {})
                or plan["id"] == flow.get("review_blueprint", {}).get("id")):
            continue
        options.append({"kind": "blueprint", "id": key, "version": plan["version"],
                        "fit": f"Provides verification for {job}.", "source_questions": sorted(plan["sources"]),
                        "missing": sorted(set(plan["required"]) - set(flow.get("specialists", []))),
                        "risk": "Check assumptions against local policy. Review rules confer no access."})
    return options


def findings(spec, name, view, rows, catalog):
    current_roles = bindings(spec, spec["workflows"][name])
    groups, jobs = defaultdict(list), defaultdict(list)
    if view["conflicts"]:
        yield {"kind": "conflict", "checks": view["conflicts"], "evidence": [],
               "next": "Resolve conflicting decisions with the owner before attributing failures."}
    for row in rows:
        run = row["run"]
        observations = row["observations"]
        if row["source_gaps"]:
            yield {"kind": "missing-input", "evidence": [run], "gaps": row["source_gaps"],
                   "next": "Refresh the source and repeat the check."}
            continue
        if not observations:
            yield {"kind": "unknown", "evidence": [run], "outcome": row["outcome"], "holds": row["holds"],
                   "next": "Record a named check and the role actually used on the next review."}
            continue
        blocked = any(o["result"] not in ("pass", "fail") for o in observations)
        if row["job"] and not blocked and not view["conflicts"] and row["outcome"] == "ready":
            jobs[row["job"]].append(run)
        for obs in observations:
            check, role, result = obs["check"], obs.get("role"), obs["result"]
            if result not in ("pass", "fail"):
                explanation = {"missing-skill": "Confirm the missing capability in the local catalog.",
                               "deliberate": "Keep the intentional hold. No repair suggested.",
                               "conflict": "Resolve the conflicting instructions with their owner.",
                               "missing-input": "Supply the missing input and repeat the check.",
                               "stale": "Refresh the source and repeat the check."}
                yield {"kind": result, "check": check, "role": role, "evidence": [run],
                       "next": explanation[result]}
                continue
            if (blocked or not role or view["conflicts"] or
                    (row["outcome"] == "held" and check not in row["holds"])):
                yield {"kind": "inconclusive", "check": check, "evidence": [run],
                       "next": "Isolate this check from other holds and record which role ran."}
                continue
            ref = row["available_skills"][role]
            groups[role, ref, check].append((run, result))
    for (role, ref, check), events in groups.items():
        failures = [run for run, result in events if result == "fail"]
        passes = [run for run, result in events if result == "pass"]
        if not failures:
            continue
        repeated = (len(failures) >= 2 and not passes and role in current_roles
                    and binding(current_roles[role]) == ref)
        yield {"kind": "repeated-failure" if repeated else "inconclusive", "role": role,
               "binding": ref, "check": check, "evidence": failures, "contrary": passes,
               "uncertainty": "Repeated association does not establish cause." if repeated else
                              "Sparse, mixed or superseded evidence. No skill quality judgment.",
               "candidates": alternatives(catalog, role, check, ref) if repeated else [],
               "next": "Compare the same input with one alternative." if repeated else
                       "Repeat the named check on a fresh, comparable input."}
    for job, runs in jobs.items():
        if len(runs) < 2:
            continue
        options = starters(spec, name, job, catalog)
        yield {"kind": "blueprint-match" if options else "no-blueprint-match", "job": job,
               "check": job, "evidence": runs, "candidates": options,
               "next": "Rehearse the verification rules." if options else
                       "No unused match in the selected catalog. Check the workflow ID or keep local practice."}


def review(base, packet, confirmed, dismiss=None, *, reader=None):
    require(reader is None or dismiss is None, "restricted review is read-only")
    report, spec, readers, rows = scope(base, packet, reader=reader)
    require(confirmed == report["scope"], "review the current scope and exclusions first")
    catalog = packet.get("catalog", {})
    output = []
    for name, group in rows.items():
        for item in findings(spec, name, readers[name], group, catalog):
            item["workflow"] = name
            # New run IDs alone do not change a recurring pattern.
            pattern = {k: v for k, v in item.items() if k not in ("evidence", "contrary")}
            pattern["counterexample"] = bool(item.get("contrary"))
            token = fingerprint([base.name, pattern, knowledge.context(spec, name),
                                 knowledge.dependencies(readers[name])])
            if reader is not None:
                output.append(dict(item, finding=fingerprint(["reader", reader, token])))
                continue
            folder = base / "dismissals"
            if folder.exists() or folder.is_symlink():
                path = directory(folder) / (token + ".json")
                if path.exists() or path.is_symlink():
                    require(read(path) == {"dismissed": token}, "damaged dismissal")
                    continue
            if dismiss == token:
                publish(directory(folder, True) / (token + ".json"), {"dismissed": token})
                return {"dismissed": token}
            output.append(dict(item, finding=token))
    require(dismiss is None, "finding unavailable or changed")
    return dict(report, findings=output)
