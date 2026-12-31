"""Data-only, project-supplied reviewer returns. Never run a checker or a tool."""
from datetime import datetime, timezone
import json
import stat
import time

from bindings import assess, freshness
from knowledge import digest
from task import directory, private, publish, read, require, text, unique

STEPS = ("assign", "prototype", "script", "draft", "asset", "queue", "execute", "provider", "revise")
OUTCOMES = ("REJECT", "PRODUCT GAP", "REVISE", "UNVERIFIED", "READY")


def applicable(selection, subject, step=None):
    return {name: rule for name, rule in selection.get("preconditions", {}).items()
            if subject.get("scope") not in rule.get("except_scopes", [])
            and (step not in STEPS or step in rule.get("steps", STEPS))}


def binding(space, records):
    start = records[0]
    # Bind the exact question and actual inputs, including a structured source checkpoint.
    return digest([space, start["selection"], start.get("decisions"), start.get("criteria"),
                   start.get("subject"), start["content"], records[1]["content"] if len(records) > 1 else None])


def source_gap(records, now):
    if len(records) < 2 or not isinstance(records[1]["content"], dict):
        return False
    packet = records[1]["content"]
    if any(row["use"] == "gap" for row in assess(packet)["checks"]):
        return True
    at = datetime.fromtimestamp(now, timezone.utc)
    return any(freshness(row["freshness"], at) != "current" for row in packet["bindings"])


def load_returns(base, workflow, item):
    folder = directory(directory(base / "reviews") / workflow)
    with private(folder / (item + ".json"), stat.S_ISREG).open("rb") as stream:
        raw = stream.read(262145)
    require(len(raw) <= 262144, "review packet too large")
    packet = json.loads(raw.decode(), object_pairs_hook=unique)
    require(isinstance(packet, dict), "expected reviews by check ID")
    return packet


def review(rule, rows, pin, now):
    """One independent return per role. A stop can arrive before the other returns."""
    reviewers = rule["reviewers"]
    require(isinstance(rows, list) and rows, "No reviewer returns")
    roles, workers, receipts = set(), set(), set()
    for row in rows:
        require(isinstance(row, dict) and row.keys() - {"decision"} == {
            "binding", "role", "source", "worker", "receipt", "isolated", "observed_at",
            "outcome", "reason", "evidence"}, "Incomplete reviewer return")
        require(row["binding"] == pin, "Review is for different inputs")
        role, worker, receipt = row["role"], row["worker"], row["receipt"]
        require(text(role) and role in reviewers and row["source"] == reviewers[role],
                "Unexpected reviewer or evidence source")
        # A recorded objection can stop work even when an independent approval is unavailable.
        require(type(row["isolated"]) is bool and (row["isolated"] or row["outcome"] != "READY")
                and text(worker) and worker == worker.strip()
                and text(receipt) and receipt == receipt.strip(), "Missing independent receipt")
        require(role not in roles and worker not in workers and receipt not in receipts,
                "Conflicting or duplicate reviewer returns")
        roles.add(role)
        workers.add(worker)
        receipts.add(receipt)
        observed = row["observed_at"]
        require(type(observed) is int and 0 <= now - observed < rule["max_age_seconds"],
                "Expired or future review")
        require("decision" not in row or (row["outcome"] != "READY" and text(row["decision"])),
                "Only a stop can propose an owner decision")
        require(row["outcome"] in OUTCOMES and text(row["reason"]) and isinstance(row["evidence"], list)
                and row["evidence"] and all(map(text, row["evidence"])), "Missing result or evidence")
    stop = min(rows, key=lambda row: OUTCOMES.index(row["outcome"]))
    if stop["outcome"] != "READY":
        return stop["outcome"], stop["reason"], stop.get("decision", rule["decision"])
    missing = reviewers.keys() - roles
    if missing:
        return "UNVERIFIED", "Missing returns from " + ", ".join(sorted(missing)), rule["decision"]
    return "READY", "All required reviews passed", None


def hold(check, reason, decision="Recheck the premise with current inputs?"):
    return dict(check=check, outcome="UNVERIFIED", reason=reason, evidence=[], decision=decision)


def evaluate(base, records, step, reviews=None):
    start = records[0]
    selection, subject = start["selection"], start["subject"]
    rules = applicable(selection, subject, step)
    pin = binding(base.name, records)
    returns = {}
    if rules:
        try:
            returns = reviews if reviews is not None else load_returns(base, selection["workflow"], subject["item"])
            require(isinstance(returns, dict), "expected reviews by check ID")
            require(returns.keys() <= selection["preconditions"].keys(), "unexpected checker fields")
        except (OSError, ValueError, RecursionError):
            return hold(next(iter(rules)), "Checker unavailable or invalid review packet")
    now = time.time()
    evidence = []
    for name, rule in rules.items():
        rows = returns.get(name)
        try:
            outcome, reason, decision = review(rule, rows, digest([pin, name]), now)
        except ValueError as exc:
            result = hold(name, str(exc))
            result["evidence"] = evidence + [dict(check=name, packet_digest=digest(rows))]
            return result
        evidence.append(dict(check=name, returns=rows))
        if outcome != "READY":
            return dict(check=name, outcome=outcome, reason=reason, evidence=evidence,
                        decision=decision)
    if rules and source_gap(records, now):
        return hold(next(iter(rules)), "Missing, disputed or stale source evidence")
    if subject["intent"] != "produce":
        return dict(check="intent", outcome="REVISE", reason="Discovery only", evidence=evidence,
                    decision="Request production for this exact scope?")
    return dict(outcome="READY", evidence=evidence)


def record(base, start, step, result):
    """Private audit only. Repeated identical attempts never create reusable grants."""
    entry = dict(result, workspace=base.name, workflow=start["selection"]["workflow"],
                 run=start.get("run"), subject=start.get("subject"), step=step)
    path = directory(base / "precondition-log", True) / (digest(entry) + ".json")
    try:
        publish(path, dict(entry, checked_at=int(time.time())))
    except FileExistsError:
        old = read(path)
        old.pop("checked_at", None)
        require(old == entry, "damaged precondition record")
