"""Read one private intake journal. Optional observations are transient host evidence."""
import argparse
from collections import defaultdict
from contextlib import nullcontext
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import intake
from task import require, text
from core_update import exclusive
from workspace import fields, identifier, space_path


class ReviewJournal(intake.Journal):
    """Take a baseline during the ordinary verified replay, without saving another copy."""
    def __init__(self, scope, decisions, since):
        self.since = since
        self.baseline = {}
        self.latest = {}
        super().__init__(scope, decisions)

    def apply(self, record):
        event = record["event"]
        if event["op"] == "capture":
            keys = event["brief"]["items"]
        elif event["op"] == "adopt":
            keys = self.dumps[event["dump"]]["brief"]["items"]
        else:
            keys = [event["key"]] if "key" in event else []
        priorities = {k: self.rows[k]["priority"] for k in keys if k in self.rows}
        super().apply(record)
        index = len(self.events)
        for key in keys:
            if (isinstance(keys, dict) and keys[key].get("change") == "repeat"
                    and priorities[key] == self.rows[key]["priority"]):
                continue
            self.latest[key] = (index, record["at"])
        if index == self.since:
            self.baseline = self.view("inspect")["items"]


def snapshot(journal, since):
    view = journal.view("inspect")
    require(0 <= since <= view["index"], "invalid baseline, recheck selected history")
    items = {}
    blocked = defaultdict(list)
    for key, row in view["items"].items():
        index, at = journal.latest[key]
        stale = bool(row["recheck"])
        # Do not echo old evidence or identifiers from invalidated dependencies.
        if stale:
            items[key] = dict(status="recheck", revision=row["revision"], at=at, index=index)
            continue
        waiting = row["waiting"]
        status = "waiting" if waiting else row["status"]
        item = dict(status=status, at=at, index=index, revision=row["revision"],
                    source=row["dump"], summary=row["summary"], owner=row["owner"],
                    priority=row["priority"], next=row["next"], waiting=waiting)
        for name in ("evidence", "run"):
            if name in row:
                item[name] = row[name]
        items[key] = item
        for dependency in waiting:
            blocked[dependency].append(key)
    # Only direct, current dependencies justify a consolidated decision request.
    decisions = [{"key": key, "waiting": blocked[key]} for key, row in items.items()
                 if row["status"] == "decision"]
    decisions.sort(key=lambda d: (items[d["key"]]["priority"], -len(d["waiting"])))
    # A prerequisite can change without any direct event on its dependents.
    changed = [key for key, row in view["items"].items()
               if items[key]["index"] > since or row != journal.baseline.get(key)]
    return dict(index=view["index"], since=since, changed=changed, items=items,
                decisions=decisions, coverage="Selected intake only. Completion is reported activity.")


def trial_result(trial):
    fields(trial, ["measure", "baseline", "observed", "target", "guard", "source"])
    require(text(trial["measure"]) and text(trial["source"]), "cite the trial measure and source")
    for key in ("baseline", "observed", "target"):
        value = trial[key]
        require(type(value) is int and value >= 0 or key == "observed" and value is None,
                "use nonnegative counts or null for an unknown observation")
    start, end, target = trial["baseline"], trial["observed"], trial["target"]
    require(start != target and trial["guard"] in ("passed", "failed", "unknown"),
            "define a change and report the safeguard")
    if trial["guard"] == "failed":
        advice = "stop"
    elif end is None or trial["guard"] == "unknown":
        advice = "unknown"
    elif target > start:
        advice = "keep" if end >= target else "adjust" if end > start else "stop"
    else:
        advice = "keep" if end <= target else "adjust" if end < start else "stop"
    return dict(trial, advice=advice)


def feedback(packet, ways):
    """The host checks independence and scope. Repeated citations count only once."""
    fields(packet, [], ["goal", "outcome", "gaps", "observations", "trial"])
    result = {"review": "ways-of-working" if ways else "project-health"}
    for name in ("goal", "outcome"):
        value = packet.get(name)
        if value is not None:
            fields(value, ["summary", "source"])
            require(all(map(text, value.values())), "cite the goal or outcome")
        result[name] = value
    gaps = packet.get("gaps", [])
    require(isinstance(gaps, list) and all(map(text, gaps)), "describe coverage gaps")
    result["gaps"] = gaps
    observations = packet.get("observations", [])
    require(isinstance(observations, list), "expected observations")
    groups = defaultdict(dict)
    for event in observations:
        fields(event, ["kind", "subject", "source", "summary"])
        kind = event["kind"]
        require(kind in ("owner", "rigger", "drift", "approval")
                and identifier(event["subject"]) and text(event["source"]) and text(event["summary"]),
                "identify the observation and its source")
        group = groups[kind, event["subject"]]
        source = event["source"].strip()
        require(source not in group or group[source] == event["summary"], "resolve conflicting evidence")
        group[source] = event["summary"]
    findings = []
    for (kind, subject), sources in groups.items():
        if not ways or kind == "approval":
            continue
        if kind == "drift" and result["goal"] is None:
            continue
        if len(sources) >= 2 or kind == "drift":
            findings.append(dict(kind=kind, subject=subject, evidence=sources))
    result["findings"] = findings
    if "trial" in packet:
        trial = trial_result(packet["trial"])
        if ways:
            result["trial"] = trial
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("scope")
    parser.add_argument("--since", type=int, default=0)
    parser.add_argument("--evidence", action="store_true", help="read authorized JSON from stdin")
    parser.add_argument("--ways-of-working", action="store_true",
                        help="include process observations and trial advice on explicit request")
    args = parser.parse_args()
    packet = {}
    if args.evidence:
        data = sys.stdin.buffer.read(intake.LIMIT + 1)
        require(len(data) <= intake.LIMIT, "reduce evidence to a short summary")
        packet = json.loads(data, object_pairs_hook=intake.unique_fields)
    extra = feedback(packet, args.ways_of_working)
    lock = (exclusive(space_path(args.scope.partition(":")[0]), wait=True)
            if ":" in args.scope else nullcontext())
    with lock:
        journal = ReviewJournal(*intake.context(args.scope), args.since)
        report = snapshot(journal, args.since)
        report.update(extra)
        print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ImportError, OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyError, TypeError) as exc:
        sys.exit(f"Check-in stopped: {exc}")
