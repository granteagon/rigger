"""Private, read-only projections for one explicitly selected workflow."""
import re

import knowledge
from bindings import assess
from blueprint import validate
from task import ID, directory, history, read, require, text
from workspace import SPACE, provider_id, bindings, current, fields, handoff_token, mapping, space_path, validate_trace


def binding(reference):
    # Legacy specialist references can be paths or free-form instructions.
    if provider_id(reference):
        return reference
    return "opaque-" + knowledge.digest(reference)[:12]


def workflow_view(base, revision, spec, name, view, catalog, *, restricted=False):
    flow = spec["workflows"][name]
    factory = flow["factory"]
    result = {"workspace": base.name, "revision": revision, "factory": factory,
              **spec["factories"][factory], "workflow": name, "purpose": flow["purpose"],
              "resources": flow.get("uses", {}), "handoffs": [] if restricted else sorted(flow.get("handoffs", {})),
              "memory": view, "skills": {}, "warnings": [],
              "settings": {"owner": f"factories.{factory}", "workflow": f"workflows.{name}",
                           "memory": "owner decision journal, scoped to this workflow"}}
    result["preconditions"] = flow.get("preconditions", {})
    result["workflow_checks"] = flow.get("checks", [])
    result["review_blueprint"] = flow.get("review_blueprint")
    if not restricted:
        result["edit"] = {"workflow": name, "settings": ["binding", "voice", "checks", "preconditions"]}
    result["settings"]["local"] = f"workflows.{name}"
    requested = {}
    pin = spec.get("blueprints", {}).get(factory)
    if pin and pin["manifest"]["workflow"]["id"] == name:
        plan = validate(pin["manifest"], compatible=False)
        require(plan["id"] == factory, "wrong Blueprint identity")
        result["blueprint"] = {k: plan[k] for k in ("id", "version", "verification")}
        if "activities" in plan:
            result["blueprint"]["activities"] = plan["activities"]
        result["settings"]["verification"] = f"blueprints.{factory}.manifest"
        result["local_overrides"] = [key for key, value in pin["generated"].items()
                                     if flow.get(key) != value]
        requested = {role: kind for kind in ("required", "optional") for role in plan[kind]}
    attached = flow.get("specialists", [])
    if catalog is not None:
        fields(catalog, ["skills"], ["voice"])
        require(all(map(provider_id, mapping(catalog["skills"]).values()))
                and ("voice" not in catalog or text(catalog["voice"])), "invalid catalog")
    elif attached:
        result["warnings"].append("No verified catalog supplied. Skill references are unconfirmed.")
    for role in sorted(set(requested) | set(attached)):
        row = {"requested": requested.get(role, "local"), "status": "missing",
               "attachment": f"workflows.{name}.specialists"}
        if role in attached:
            ref = bindings(spec, flow)[role]
            local = role in flow.get("bindings", {})
            uses = [name] if restricted else sorted(
                key for key, other in spec["workflows"].items() if bindings(spec, other).get(role) == ref)
            definition = f"workflows.{name}.bindings.{role}" if local else f"specialists.{role}"
            row.update(reference=binding(ref), definition=definition, status="referenced", uses=uses)
            if catalog is not None and provider_id(ref):
                row["status"] = "verified" if catalog["skills"].get(role) == ref else "missing"
        if row["status"] == "missing":
            result["warnings"].append(f"Check {role} for {name}. No matching binding.")
        result["skills"][role] = row
    # Only a verified catalog default can be overridden. Never interpret specialist prose.
    voice = lambda subject: "voice" in re.split("[-_]", subject)
    rules = [d for d in view["decisions"] if voice(d["subject"])]
    if any(voice(s) for s in view["conflicts"]):
        result["voice"] = {"source": "conflict", "instructions": []}
    elif rules:
        result["voice"] = {"source": "workflow decisions override the catalog default",
                           "instructions": [d["value"] for d in rules]}
    elif "voice" in flow:
        result["voice"] = {"source": "workflow override", "instructions": [flow["voice"]]}
    elif catalog and "voice" in catalog and any(
            voice(role) and row["status"] == "verified" for role, row in result["skills"].items()):
        result["voice"] = {"source": "verified catalog", "instructions": [catalog["voice"]]}
    else:
        result["voice"] = {"source": "unknown", "instructions": []}
    return result


def authorize(start, name, spec, view):
    pinned = start["selection"]
    flow = spec["workflows"][name]
    factory = flow["factory"]
    owner = spec["factories"][factory]
    require(pinned["workflow"] == name and pinned["factory"] == factory
            and pinned["owner"] == owner["owner"] and pinned.get("discipline") == owner.get("discipline")
            and pinned["purpose"] == flow["purpose"], "reader context changed")
    # A superseding revision permits comparison of revision numbers only.
    # Never expose a withdrawn, conflicted or no-longer-visible dependency.
    require(start.get("decisions", {}).keys() <= knowledge.dependencies(view).keys(),
            "decision access changed")
    for resource, item in pinned["resources"].items():
        require(resource in flow.get("uses", {}) and item["access"] == flow["uses"][resource]["access"],
                "resource access changed")


def delivered(base, key, header, flow):
    # Report the sender receipt only. The receiving workflow owns its child history.
    sent = []
    pinned = header["selection"]
    for target, label in pinned["handoffs"].items():
        if flow.get("handoffs", {}).get(target) != label:
            continue
        token = handoff_token(key, target)
        try:
            child = read(directory(directory(base / "runs") / token) / "00000000.json")
        except FileNotFoundError:
            continue
        if (child.get("run") == base.name + "/" + token and child.get("layout") == header["layout"]
                and child["selection"]["workflow"] == target
                and child.get("handoff") == {"from": pinned["workflow"], "deliverable": label}):
            if "incident" in child:
                from incidents import access
                revision, spec = current(base)
                try:
                    access(base, child, target, spec, revision)
                except ValueError:
                    continue
            sent.append(target)
    return sorted(sent)


def authorized_history(base, key, name, spec, view):
    require(re.fullmatch(re.escape(base.name) + "/" + ID, key), "wrong workspace")
    folder = directory(directory(base / "runs") / key.split("/")[1])
    header = read(folder / "00000000.json")
    if "incident" in header:
        from incidents import access
        revision, live = current(base)
        access(base, header, name, live, revision)
    authorize(header, name, spec, view)
    records, pending = history(folder, key)
    require(records[0] == header, "changed run")
    source = header.get("handoff", {}).get("from")
    if source:
        route = spec["workflows"].get(source, {}).get("handoffs", {})
        require(name in route and route[name] == header["handoff"]["deliverable"], "handoff retired")
    return records, pending


def differences(then, now):
    return {key: {"then": then.get(key), "now": now.get(key)}
            for key in sorted(then.keys() | now.keys()) if then.get(key) != now.get(key)}


def changes_since(header, spec, view, revision):
    """Compare authorized configuration only. Do not reopen live resources or old decision text."""
    pinned = header["selection"]
    flow = spec["workflows"][pinned["workflow"]]
    old = {k: binding(v) for k, v in pinned["specialists"].items()}
    now = {k: binding(v) for k, v in bindings(spec, flow).items()}
    pin = spec.get("blueprints", {}).get(flow["factory"], {}).get("manifest")
    if pin and pin["workflow"]["id"] != pinned["workflow"]:
        pin = None
    prior = pinned.get("blueprint")
    return {"revision": revision, "skills": differences(old, now),
            "decisions": differences(header["decisions"], knowledge.dependencies(view))
            if "decisions" in header else "unknown",
            "settings": [k for k in ("voice", "checks", "preconditions", "review_blueprint") if pinned.get(k) != flow.get(k)],
            "blueprint": differences({k: (prior or {}).get(k) for k in ("id", "version")},
                                     {k: (pin or {}).get(k) for k in ("id", "version")}),
            "resource_checks": differences({k: v["checks"] for k, v in pinned["resources"].items()},
                                           {k: v["checks"] for k, v in flow.get("uses", {}).items()})}


def run_view(base, key, name, spec, view, summary=False, *, restricted=False, revision=None):
    records, pending = authorized_history(base, key, name, spec, view)
    header = records[0]
    pinned = header["selection"]
    review = next((r for r in records if r["step"] == "reviewed"), {})
    trace = validate_trace(review["trace"], header) if "trace" in review else {}
    data = {"run": key, "status": records[-1]["step"] if pending else "complete",
            "outcome": trace.get("outcome", "unknown"), "layout": header["layout"]}
    if summary:
        return data
    plan = pinned.get("blueprint")
    data.update(factory=pinned["factory"], workflow=name, received_from=None if restricted else header.get("handoff", {}).get("from"),
                handed_off_to=delivered(base, key, header, spec["workflows"][name]) if review and not restricted else [],
                blueprint={k: plan[k] for k in ("id", "version")} if plan else None,
                checks={k: v["checks"] for k, v in pinned["resources"].items()},
                verification=plan["verification"] if plan else [],
                reviewed_checks={k: sorted(v) for k, v in review.get("checks", {}).items()},
                available_skills={k: binding(v) for k, v in pinned["specialists"].items()},
                available_decisions=header.get("decisions", "unknown"),
                used_skills=trace.get("skills", "unknown"), cited_decisions=trace.get("decisions", "unknown"),
                holds=trace.get("holds", "unknown"),
                outputs=[{"checkpoint": i, "step": r["step"]} for i, r in enumerate(records)
                         if r["step"] in ("draft", "reviewed")])
    data["observations"] = trace.get("observations", [])
    data["job"] = trace.get("job")
    data["preconditions"] = pinned.get("preconditions", {})
    data["workflow_checks"] = pinned.get("checks", [])
    data["review_blueprint"] = pinned.get("review_blueprint")
    data["source_gaps"] = []
    if len(records) > 1 and isinstance(records[1]["content"], dict):
        checks = assess(records[1]["content"], header["content"]["sources"])["checks"]
        data["source_gaps"] = sorted({c["freshness"] if c["freshness"] != "current" else c["state"]
                                      for c in checks if c["use"] == "gap"})
    if revision is not None:
        data["since_run"] = changes_since(header, spec, view, revision)
    if not trace:
        data["warning"] = "No usage record. The pinned setup only shows what was available."
    return data


def recent(base, name, spec, view):
    rows = []
    for folder in directory(base / "runs").iterdir():
        if not re.fullmatch(ID, folder.name):
            continue
        try:
            key = base.name + "/" + folder.name
            row = run_view(base, key, name, spec, view, summary=True)
            rows.append(((folder / "00000000.json").stat().st_mtime_ns, key, row))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
            # A missing, malformed or inaccessible sibling must not leak its identity.
            continue
    return [row for _, _, row in sorted(rows, reverse=True)[:10]]


def inspect(args, catalog):
    require(args.workflow and not (args.all or args.personal), "choose a reader")
    require(not args.compare or args.run, "select a run to compare")
    if args.run:
        require(not args.catalog and re.fullmatch(SPACE + "/" + ID, args.run), "invalid run scope")
        space = args.run.split("/")[0]
        require(not args.space or args.space == space, "wrong workspace")
    else:
        require(args.space, "select a workspace")
        space = args.space
    base = space_path(space)
    revision, spec = current(base)
    name = args.workflow
    restricted = bool(args.reader)
    view = knowledge.recall(spec, knowledge.journal(base)[0], name)
    if not args.run:
        result = workflow_view(base, revision, spec, name, view, catalog, restricted=restricted)
        result["recent_runs"] = recent(base, name, spec, view)
        return result
    first = run_view(base, args.run, name, spec, view, restricted=restricted, revision=revision)
    if not args.compare:
        return first
    other = run_view(base, args.compare, name, spec, view, restricted=restricted, revision=revision)
    return {"before": first, "after": other,
            "changed": sorted(k for k in first.keys() | other.keys()
                              if k not in ("run", "since_run") and first.get(k) != other.get(k))}
