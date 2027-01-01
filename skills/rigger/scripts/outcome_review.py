"""Record outcome evidence at workspace run close and project a read-only UTC daily review."""
from collections import Counter
from datetime import datetime, timezone
import re

from bindings import assess, timestamp
import inspection
import knowledge
from task import ID, directory, history, read, require, text
import workspace


def unknown(header):
    forecast = header.get("forecast", {})
    return dict(predicted_effect=forecast.get("predicted_effect"), progress="unknown", observed=None, gap="Outcome evidence missing",
                owner=forecast.get("owner"), due=None, next_decision="Check the predicted outcome with its reader", cost_cents=None)


def cents(value):
    return type(value) is int and value >= 0


def checked_sources(records, at):
    """Use only the workflow's bound resources. Reassess freshness at close."""
    packet = records[1]["content"]
    if not isinstance(packet, dict):
        return []
    require(timestamp(packet["as_of"]) <= at, "source assessment is in the future")
    rows = assess(dict(packet, as_of=at.isoformat()))["checks"]
    bound = records[0]["selection"]["resources"]
    checks = []
    for check, row in zip(rows, packet["bindings"]):
        if check["source"] not in bound:
            continue
        rule = row["freshness"]
        if isinstance(rule, dict) and "revision" in rule and rule["revision"] != bound[check["source"]]["revision"]:
            check.update(use="gap", freshness="wrong revision")
        checks.append(dict(check, evidence=row["evidence"]))
    return checks


def diagnostic(options, available):
    require(isinstance(options, list), "expected a list of diagnostic options")
    eligible = []
    for item in options:
        workspace.fields(item, ["name", "requires", "if_yes", "if_no", "cost_cents", "exposure", "removal_cents"])
        require(all(text(item[k]) for k in ("name", "if_yes", "if_no", "exposure"))
                and workspace.strings(item["requires"]) and item["requires"]
                and cents(item["cost_cents"]) and cents(item["removal_cents"]), "incomplete diagnostic comparison")
        if item["if_yes"].strip() != item["if_no"].strip() and set(item["requires"]) <= available:
            eligible.append(item)
    return min(eligible, key=lambda d: (d["cost_cents"] + d["removal_cents"], d["name"]), default=None)


def close_report(packet, records, at):
    workspace.fields(packet, ["predicted_effect", "progress", "observed", "gap", "owner", "due", "next_decision",
                              "cost_cents"], ["diagnostics", "practice", "resolves"])
    progress = packet["progress"]
    require(text(packet["predicted_effect"]) and text(packet["next_decision"]), "describe prediction and next decision")
    require(progress in ("improved", "flat", "regressed", "unknown"), "choose an outcome disposition")
    require(packet["owner"] is None or text(packet["owner"]), "name the owner or record null")
    require(packet["gap"] is None or text(packet["gap"]), "describe the evidence gap")
    if packet["due"] is not None:
        timestamp(packet["due"])
    require(packet["cost_cents"] is None or cents(packet["cost_cents"]), "supply measured cost in USD cents or null")
    checks = checked_sources(records, at)
    missing = {row["source"] for row in checks if row["use"] == "gap"}
    available = {row["source"] for row in checks} - missing
    if missing and packet["gap"] is None:
        packet = dict(packet, gap="Missing current evidence: " + ", ".join(sorted(missing)))
    if progress == "unknown":
        require(packet["observed"] is None and text(packet["gap"]), "unknown outcome needs an explicit gap")
    else:
        workspace.fields(packet["observed"], ["source", "finding"])
        require(text(packet["observed"]["finding"]) and text(packet["observed"]["source"])
                and packet["observed"]["source"] in available,
                "cite a current observed source bound to this workflow")
    report = dict(packet, source_checks=checks)
    if "diagnostics" in packet:
        require(text(packet["gap"]), "name the gap the diagnostic investigates")
        report["recommended_diagnostic"] = diagnostic(packet["diagnostics"], available)
    if "practice" in packet:
        practice = packet["practice"]
        workspace.fields(practice, ["name", "predicted_effect", "trial", "trial_until", "retire_if"])
        require(all(text(v) for v in practice.values()) and timestamp(practice["trial_until"]) > at,
                "give the proposed practice a forecast, a bounded trial and a retirement condition")
        report["practice"] = dict(practice, status="proposed")
    if "resolves" in packet:
        require(workspace.strings(packet["resolves"]) and progress != "unknown",
                "resolving prior gaps requires observed outcome evidence")
    return report


def allowed(base, start, reader, revision, spec, view):
    if start["selection"]["workflow"] != reader:
        return False
    if "handoff" in start:
        edge = start["handoff"]
        route = spec["workflows"].get(edge["from"], {}).get("handoffs", {})
        if route.get(reader) != edge["deliverable"]:
            return False
    try:
        inspection.authorize(start, reader, spec, view)
        if "incident" in start:
            from incidents import access
            access(base, start, reader, spec, revision)
    except ValueError:
        return False
    # Historical evidence cannot follow a resource ID that was redirected, or
    # an obsolete decision whose ID is still visible at a different revision.
    revisions = knowledge.dependencies(view)
    for key, number in start.get("decisions", {}).items():
        if revisions.get(key) != number:
            return False
    for key, pinned in start["selection"]["resources"].items():
        location = "reference" if "reference" in pinned else "checkout"
        if pinned[location] != spec["resources"][key].get(location):
            return False
    return True


def check_resolutions(base, reader, report):
    revision, spec = workspace.current(base)
    view = knowledge.recall(spec, knowledge.journal(base)[0], reader)
    usable = {c["source"] for c in report["source_checks"] if c["use"] != "gap"}
    usable -= {c["source"] for c in report["source_checks"] if c["use"] == "gap"}
    for key in report["resolves"]:
        require(re.fullmatch(re.escape(base.name) + "/" + ID, key), "select a gap in this workspace")
        folder = workspace.run_folder(key)
        require(allowed(base, read(folder / "00000000.json"), reader, revision, spec, view), "gap outside reader scope")
        records, pending = history(folder, key)
        previous = records[-1].get("outcome", unknown(records[0]))
        require(not pending and previous["gap"], "select a closed run with an evidence gap")
        missing = {c["source"] for c in previous.get("source_checks", []) if c["use"] == "gap"}
        require(missing <= usable, "previously missing source still has no current evidence")


def recorded_at(folder, index, record):
    if "closed_at" in record:
        return timestamp(record["closed_at"])
    return datetime.fromtimestamp((folder / f"{index:08d}.json").stat().st_mtime, timezone.utc)


def delivery_time(base, folder, header):
    origin = header.get("incident", {}).get("from_run")
    if origin:
        from authority import events
        sender = read(workspace.run_folder(origin) / "00000000.json")
        assignment = directory(directory(base / "assignments") / sender["assignment"]["assignment"])
        receipt = next(e for e in events(assignment) if e["kind"] == "accept" and e["run"] == header["run"])
        return timestamp(receipt["at"]).astimezone(timezone.utc)
    return recorded_at(folder, 0, header)


def daily(base, reader, as_of):
    import economics
    cutoff = timestamp(as_of).astimezone(timezone.utc)
    day = cutoff.date()
    revision, spec = workspace.current(base)
    view = knowledge.recall(spec, knowledge.journal(base)[0], reader)
    activity, closed, gaps, resolved, handoffs = [], [], {}, set(), Counter()
    for folder in sorted(directory(base / "runs").iterdir()):
        if not re.fullmatch(ID, folder.name):
            continue
        key = base.name + "/" + folder.name
        try:
            header = read(directory(folder) / "00000000.json")
        except FileNotFoundError:
            continue  # Reserved child, no published run yet.
        if not allowed(base, header, reader, revision, spec, view):
            continue
        records, _ = history(folder, key)
        deliveries = []
        if "handoff" in header:
            deliveries.append((header["handoff"]["from"], reader, delivery_time(base, folder, header)))
        for target in inspection.delivered(base, key, header, spec["workflows"][reader]):
            child = directory(folder.parent / workspace.handoff_token(key, target))
            deliveries.append((reader, target, delivery_time(base, child, read(child / "00000000.json"))))
        steps = []
        for sender, target, when in deliveries:
            if when.date() == day and when <= cutoff:
                handoffs[sender, target] += 1
                steps.append("handoff")
        for i, record in enumerate(records):
            when = recorded_at(folder, i, record)
            if when > cutoff:
                continue
            today = when.date() == day
            if today:
                steps.append(record["step"])
            if record["step"] == "learning":
                report = record.get("outcome", unknown(header))
                row = dict(report, run=key)
                if today:
                    closed.append(row)
                if report["gap"]:
                    gaps[key] = row
                resolved.update(report.get("resolves", []))
        if steps:
            activity.append({"run": key, "steps": steps})
    for row in [*closed, *gaps.values()]:
        if "resolves" in row:
            row["resolves"] = [key for key in row["resolves"] if key in gaps]
    outstanding = [dict(row, overdue=bool(row["due"] and timestamp(row["due"]) <= cutoff),
                        unowned=row["owner"] is None) for key, row in gaps.items() if key not in resolved]
    outstanding.sort(key=lambda row: (not row["overdue"], not row["unowned"], row["run"]))
    measured = {row["run"] for row in closed if row["cost_cents"] is not None}
    improved = {row["run"] for row in closed if row["progress"] == "improved"}
    return dict(workspace=base.name, reader=reader, day=day.isoformat(), closed=closed, open_gaps=outstanding,
                strategy_decisions=economics.open_decisions(base, reader, cutoff, revision, spec),
                activity=activity, activity_without_observed_progress=[a["run"] for a in activity if a["run"] not in improved],
                known_cost_cents=sum(r["cost_cents"] for r in closed if r["cost_cents"] is not None),
                cost_unknown=[a["run"] for a in activity if a["run"] not in measured],
                repeated_handoffs=[{"from": source, "to": target, "deliveries": count}
                                   for (source, target), count in sorted(handoffs.items()) if count > 1])
