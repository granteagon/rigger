"""Optional private reviews on return. No scheduler, transcript store or task dispatch."""
import argparse
from contextlib import nullcontext
from datetime import date, timedelta
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import intake
from core_update import exclusive
from knowledge import digest
from task import read, require
from workspace import space_path

CADENCES = ("weekly", "monthly", "quarterly")
LEASE = 15 * 60


def next_due(today, cadence):
    if cadence == "weekly":
        return today + timedelta(days=7 - today.weekday())
    months = 3 if cadence == "quarterly" else 1
    next_month = (today.month - 1) // months * months + months
    return date(today.year + next_month // 12, next_month % 12 + 1, 1)


def save(path, scope, state):
    # No .json or .claim suffix: intake owns those files. Publish only complete state.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(json.dumps(dict(state=state, digest=digest([scope, state]))).encode())
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def load(path, scope):
    if not path.exists() and not path.is_symlink():
        return None
    packet = read(path)
    require(isinstance(packet, dict) and isinstance(packet.get("state"), dict)
            and packet.get("digest") == digest([scope, packet["state"]]), "damaged review preference")
    return packet["state"]


def checkpoint(journal, index):
    require(0 <= index <= len(journal.events), "missing review history")
    return digest(journal.events[index - 1]) if index else None


def view(state, now):
    status = "paused" if state["paused"] else "active"
    if state["claim"] and state["claim"]["expires"] > now:
        status = "busy"
    return dict(status=status, cadence=state["cadence"], due=state["due"],
                since=state["since"], last_review=state["last_review"])


def run(args):
    scope, decisions = intake.context(args.scope)
    action = args.action
    base = intake.folder(scope, create=action == "enable")
    with exclusive(base, wait=True) if base else nullcontext():
        path = base / "review-cycle" if base else None
        now = int(time.time())
        today = date.fromtimestamp(now)
        state = load(path, scope) if base else None
        if action == "off":
            if state:
                path.unlink()
            return {"status": "off"}
        if state is None and action not in ("preview", "enable"):
            require(action in ("status", "claim"), "reviews are off")
            return {"status": "off"}
        if action == "status":
            return view(state, now)
        if action in ("preview", "enable"):
            require(not state or not state["paused"], "resume paused reviews explicitly")
            if not state:
                journal = intake.Journal(scope, decisions)
                state = dict(since=len(journal.events), prefix=journal.previous, last_review=None)
            if state.get("cadence") != args.cadence:
                state.update(cadence=args.cadence, due=next_due(today, args.cadence).isoformat(),
                             paused=False, claim=None)
                if action == "enable":
                    save(path, scope, state)
            result = view(state, now)
            return dict(result, status="preview") if action == "preview" else result
        elif action in ("pause", "resume"):
            if action == "pause":
                state["claim"] = None
            state["paused"] = action == "pause"
        elif action == "claim":
            result = view(state, now)
            if result["status"] != "active" or today < date.fromisoformat(state["due"]):
                return result
            journal = intake.Journal(scope, decisions)
            require(checkpoint(journal, state["since"]) == state["prefix"], "review history changed")
            claim = dict(token=secrets.token_hex(16), index=len(journal.events),
                         prefix=journal.previous, expires=now + LEASE, decisions=digest(decisions))
            state["claim"] = claim
            save(path, scope, state)
            return dict(result, status="claimed", token=claim["token"], index=claim["index"])
        elif action == "finish":
            claim = state["claim"]
            require(claim and claim["token"] == args.token and now < claim["expires"],
                    "stale review claim")
            journal = intake.Journal(scope, decisions)
            # A new event could withdraw an item. Drop this draft and retry from the old baseline.
            if journal.previous != claim["prefix"] or digest(decisions) != claim["decisions"]:
                state["claim"] = None
                save(path, scope, state)
                raise ValueError("review inputs changed, discard the draft and claim again")
            state.update(since=claim["index"], prefix=claim["prefix"], claim=None,
                         due=next_due(today, state["cadence"]).isoformat(), last_review=today.isoformat())
        save(path, scope, state)
        return view(state, now)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("scope")
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("preview", "enable"):
        commands.add_parser(name).add_argument("cadence", choices=CADENCES)
    for name in ("status", "pause", "resume", "off", "claim"):
        commands.add_parser(name)
    commands.add_parser("finish").add_argument("token")
    args = parser.parse_args()
    lock = (exclusive(space_path(args.scope.partition(":")[0]), wait=True)
            if ":" in args.scope else nullcontext())
    with lock:
        print(json.dumps(run(args)))


if __name__ == "__main__":
    try:
        main()
    except (ImportError, OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Review cycle stopped: {exc}")
