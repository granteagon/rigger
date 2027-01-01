"""Private assignment receipts for owner reports. The host supplies evidence and timing."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core_update import exclusive
from task import directory, history, publish, read, require, text, unique
import workspace

FIELDS = {"priorities": ("priority", "blocked", "available", "questions"),
          "ways": ("problem", "cause", "options", "collaboration", "proposal")}


def invoke(helper, *args, data=None):
    result = subprocess.run([sys.executable, "-IB", Path(__file__).with_name(helper + ".py"), *map(str, args)],
                            input=data if isinstance(data, str) else json.dumps(data), text=True,
                            capture_output=True, timeout=30)
    require(result.returncode == 0, result.stderr.strip() or "report helper failed")
    return json.loads(result.stdout)


def specification(name, scope):
    owner = "Product Owner" if name == "priorities" else "Ways of Working"
    return {"name": owner, "factories": {"review": {"owner": owner}},
            "resources": {"project": {"reference": scope, "revision": "1"}},
            "workflows": {name: {"factory": "review", "purpose": "Private advisory report",
                                 "uses": {"project": {"access": "read", "checks": ["references"]}}}}}


def validate(name, packet):
    workspace.fields(packet, [*FIELDS[name], "evidence"])
    require(all(text(packet[k]) and len(packet[k]) <= 600 for k in FIELDS[name]), "use short, nonempty answers")
    refs = packet["evidence"]
    require(isinstance(refs, list) and 1 <= len(refs) <= 12 and all(text(s) and len(s) <= 240 for s in refs),
            "cite one to twelve short project references")
    return packet


def checkpoints(packet):
    raw = json.dumps(packet, sort_keys=True)
    refs = "; ".join(packet["evidence"])
    return [("evidence", raw), ("draft", raw),
             ("reviewed", dict(summary="Required fields and source references present.",
                               checks={"project": {"references": refs}})),
             ("learning", "Advisory only. No project change or outcome inferred.")]


def record(run, name, packet):
    folder = workspace.run_folder(run)
    records, _ = history(folder, run)
    # The first checkpoint pins the full proposal so an interrupted finish cannot mix two reports.
    if len(records) > 1:
        saved = validate(name, json.loads(records[1]["content"], object_pairs_hook=unique))
        require(packet is None or saved == packet, "this slot already has a different report")
        if packet is None:
            packet = saved
    if packet is None:
        return {}
    steps = checkpoints(packet)
    for index, (step, data) in enumerate(steps, 1):
        if index < len(records):
            expected = data["summary"] if isinstance(data, dict) else data
            require(records[index]["step"] == step and records[index]["content"] == expected,
                    "unexpected report checkpoint")
        elif len(records) < 5:
            return {"pending_report": packet}
    require(len(records) == 5, "unexpected report history")
    return {"report": packet}


def finish(run, name, packet):
    # Replay a verified prefix after interruption. Workspace saves retain their own layout and review gates.
    snapshot = record(run, name, packet)
    if "report" in snapshot:
        return snapshot
    steps = checkpoints(packet)
    first = len(history(workspace.run_folder(run), run)[0])
    for index, (step, data) in enumerate(steps, 1):
        if index >= first:
            invoke("workspace", "save", run, index, step, data=data)
    return record(run, name, packet)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["preview", "status", "run", "finish", "pause", "resume"])
    parser.add_argument("day", nargs="?")
    parser.add_argument("--routine", choices=FIELDS, default="priorities")
    parser.add_argument("--slot", choices=["manual", "morning", "evening"], default="manual")
    args = parser.parse_args()
    name, action = args.routine, args.action
    require(args.day or action not in ("run", "finish"), "specify a date for this report")
    args.day = args.day or date.today().isoformat()
    require(date.fromisoformat(args.day).isoformat() == args.day, "use YYYY-MM-DD")
    work = args.day + "-" + args.slot
    packet = validate(name, json.load(sys.stdin, object_pairs_hook=unique)) if action == "finish" else None
    common = subprocess.check_output(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                     text=True).rstrip("\n")
    scope = hashlib.sha256(bytes(Path(common).resolve())).hexdigest()
    info = dict(routine=name, work=work, configured=False, fields=[*FIELDS[name], "evidence"])
    root = Path.home() / ".rigger"
    store = root / "briefings"
    binding = store / (scope + "-" + name + ".json")
    for path in (root, store):
        if not path.exists() and action in ("preview", "status"):
            return info
        directory(path, create=action == "run")
    with exclusive(store, wait=True):
        spec = specification(name, scope)
        if not binding.exists():
            if action in ("preview", "status"):
                return info
            require(action == "run", "no briefing started in this project")
            space = invoke("workspace", "create", data=spec)["workspace"]
            invoke("assignment", "create", space, name, name)
            publish(binding, {"workspace": space})
        space = read(binding)["workspace"]
        require(workspace.current(workspace.space_path(space)) == (1, spec), "briefing layout changed")
        pair = (space, name)
        if action in ("pause", "resume"):
            invoke("assignment", action, *pair)
        control = invoke("assignment", "controls", *pair)
        require(control["agreement"] == {"workflow": name, "layout": 1}, "briefing agreement changed")
        info.update(configured=True, paused=control["paused"], workspace_paused=control["workspace_paused"])
        if action in ("run", "finish") and (info["paused"] or info["workspace_paused"]):
            return dict(info, status="held")
        if action == "run":
            brief = {"task": f"Report {name} for {work}. Advice only.", "sources": ["project"]}
            receipt = invoke("assignment", "wake", *pair, work, data=brief)
        else:
            receipt = invoke("assignment", "status", *pair, work)
        if receipt["status"] != "confirmed":
            require(action != "finish", "no confirmed start for this slot")
            return dict(info, status=receipt["status"])
        run = receipt["run"]
        outcome = finish(run, name, packet) if packet else record(run, name, None)
        return dict(info, run=run, status="complete" if "report" in outcome else "pending", **outcome)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Briefing stopped: {exc}")
