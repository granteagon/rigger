"""Compare owner-selected completed runs without following handoffs or scanning a workspace."""
from bindings import assess
from blueprint import fingerprint, portable, valid_capability
from inspection import authorized_history, binding
import knowledge
from task import directory, publish, read, require, text
from workspace import current, fields, identifier, strings, validate_trace

WORDING = ("trigger", "technique", "capability", "verification", "failure_case", "limits")


def observe(records, job, criterion):
    start = records[0]
    review = next(r for r in records if r["step"] == "reviewed")
    if "trace" not in review:
        return None, "No recorded review evidence."
    trace = validate_trace(review["trace"], start)
    if trace.get("job") != job:
        return None, "Different or unknown job."
    checks = {o["check"]: o["result"] for o in trace.get("observations", [])}
    if checks.get(criterion) not in ("pass", "fail"):
        return None, "No comparable result for this criterion."
    if trace["outcome"] != "ready" or any(v not in ("pass", "fail") for v in checks.values()):
        return None, "Unresolved input, instruction or review."
    if isinstance(records[1]["content"], dict):
        sources = assess(records[1]["content"], start["content"]["sources"])
        if any(c["use"] == "gap" for c in sources["checks"]):
            return None, "Missing or stale input."
    pin = start["selection"]
    practices = {("skill", role, binding(pin["specialists"][role])) for role in trace["skills"]}
    practices.update(("check", key, "") for key in checks if key != criterion)
    if "handoff" in start:
        practices.add(("handoff", start["handoff"]["from"], ""))
    return {"run": start["run"], "result": checks[criterion], "practices": practices,
            "private": bool(trace["decisions"] or pin.get("voice"))}, None


def describe(practice, job, criterion):
    kind, key, ref = practice
    technique = {"skill": f"Use {ref} for {key}.", "check": f"Check {key} during review.",
                 "handoff": f"Request a reviewed deliverable from {key}."}[kind]
    return {"trigger": job, "technique": technique,
            "capability": key if kind == "skill" else "review-" + kind,
            "verification": f"Pass {criterion} without a reviewer correction.",
            "failure_case": f"An otherwise comparable draft needed a correction to {criterion}.",
            "limits": "Selected examples only. Check a new case and a counterexample before reuse."}


def compare(base, name, packet):
    fields(packet, ["job", "criterion", "before", "after"])
    job, criterion = packet["job"], packet["criterion"]
    require(identifier(job) and identifier(criterion), "select a job and a named check")
    before, after = packet["before"], packet["after"]
    require(strings(before) and before and strings(after) and after and len(before + after) <= 100
            and set(before).isdisjoint(after), "select up to 100 distinct before and after runs")
    revision, spec = current(base)
    view = knowledge.recall(spec, knowledge.journal(base)[0], name)
    require(not view["conflicts"], "resolve decision conflicts before nomination")
    rows, histories, excluded = {}, {}, []
    for key in before + after:
        records, pending = authorized_history(base, key, name, spec, view)
        require(not pending, "nominate completed runs only")
        histories[key] = records
        row, reason = observe(records, job, criterion)
        if reason:
            excluded.append({"run": key, "reason": reason})
        else:
            rows[key] = row
            if row["private"]:
                excluded.append({"run": key, "result": row["result"],
                                 "reason": "Local voice or cited decisions may explain this result."})
    source = fingerprint([base.name, revision, name, spec["workflows"][name], view, packet, histories])
    controls = [rows[k] for k in before if k in rows and not rows[k]["private"]]
    shortlist = []
    observed = {practice for k in after if k in rows for practice in rows[k]["practices"]}
    for practice in sorted(observed):
        treated = [rows[k] for k in after if k in rows and practice in rows[k]["practices"]
                   and not rows[k]["private"]]
        wins = [r["run"] for r in treated if r["result"] == "pass"]
        misses = [r["run"] for r in treated if r["result"] == "fail"]
        corrections = [r["run"] for r in controls if r["result"] == "fail"]
        token = fingerprint([source, practice])
        info = {"kind": practice[0], "candidate": token, **describe(practice, job, criterion),
                "before": {"total": len(controls), "corrections": corrections},
                "after": {"total": len(treated), "passed": wins, "exceptions": misses}}
        reason = None
        if any(practice in r["practices"] for r in controls):
            reason = "Already present in the comparison group."
        elif not corrections:
            reason = "No observed baseline correction to avoid."
        elif not treated:
            reason = "Success depends on private context."
        elif len(wins) < 2:
            reason = "Too few observed successes to rule out a one-off."
        elif len(misses) * len(controls) >= len(corrections) * len(treated):
            reason = "The correction rate did not improve."
        elif rejected(base, token):
            reason = "Owner declined this nomination."
        if reason:
            excluded.append(dict(info, reason=reason))
        else:
            companions = sorted({p[0] + ":" + p[1] for r in treated for p in r["practices"] - {practice}})
            shortlist.append(dict(info, other_practices=companions,
                                  uncertainty="Input difficulty, other practices or reviewer changes may explain the difference."))
    report = {"private": True, "workflow": name, "job": job, "criterion": criterion,
              "shortlist": shortlist, "excluded": excluded,
              "observations": [{"run": k, "result": r["result"], "group": "before" if k in before else "after"}
                               for k, r in rows.items()]}
    return report, histories, view


def rejected(base, token):
    folder = base / "rejected-practices"
    if not folder.exists() and not folder.is_symlink():
        return False
    path = directory(folder) / (token + ".json")
    if not path.exists() and not path.is_symlink():
        return False
    require(read(path) == {"rejected": token}, "invalid rejection record")
    return True


def choose(base, name, packet, reject=False):
    fields(packet, ["nomination", "candidate"], [] if reject else ["wording"])
    report, histories, view = compare(base, name, packet["nomination"])
    token = packet["candidate"]
    choice = next((c for c in report["shortlist"] if c["candidate"] == token), None)
    require(choice, "missing, rejected or changed candidate. Review the nomination again")
    if reject:
        publish(directory(base / "rejected-practices", True) / (token + ".json"), {"rejected": token})
        return {"rejected": token}, None, None
    wording = packet.get("wording", {})
    fields(wording, WORDING)
    require(all(map(text, wording.values())) and valid_capability(wording["capability"]),
            "rewrite all six fields and name a portable capability")
    portable(wording)
    return {"private": True, "wording": wording, "selection": fingerprint(["selected", packet])}, histories, view
