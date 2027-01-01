"""A one-assignment scheduling host. launchd invokes tick; health runs independently."""
import argparse
from datetime import timedelta
import json
import plistlib
import secrets
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import authority
from bindings import timestamp
from investigation import now
from releases import atomic
from task import directory, publish, read, require, text, validate
import workspace


def initial():
    return dict(active=False, events={}, timers={}, runs={}, missed=[], duplicates=0,
                last_success=None, last_attempt=None, failures=0, last_failure=None, ticks=0, driver_calls=0)


def load(folder):
    if folder.exists():
        path = directory(folder) / "state.json"
        if path.exists():
            return read(path)
    return initial()


def save(folder, state):
    atomic(folder / "state.json", json.dumps(state).encode())


def mailbox(folder, create=False):
    return directory(folder.parent / "owner-inbox", create)


def deliver(folder, key, packet):
    path = mailbox(folder, True) / (key + ".json")
    if path.exists():
        require(read(path) == packet, "notification identity conflict")
    else:
        publish(path, packet)


def status(state, at):
    mode = "scheduled" if state["active"] else "manual-only"
    health = mode
    if state["active"]:
        beat = timestamp(state["last_success"] or state["activated_at"])
        if at > beat + timedelta(seconds=state["interval"] * 3):
            health = "stale"
        elif state.get("errors"):
            health = "failing"
        else:
            health = "healthy" if state["last_success"] else "awaiting-first-tick"
    due = [e["due"] for e in state["events"].values() if not e["done"]] + list(state["timers"].values())
    return dict(mode=mode, health=health, next_wake=min(due, key=timestamp) if due else None,
                last_success=state["last_success"], last_attempt=state["last_attempt"],
                failures=state["failures"], last_failure=state["last_failure"], errors=state.get("errors", []),
                ticks=state["ticks"], driver_calls=state["driver_calls"],
                confirmed_runs=state["runs"], duplicate_deliveries=state["duplicates"],
                missed_deadlines=state["missed"])


def enqueue(state, args, payload, at):
    require(text(args.event) and text(args.work), "supply stable event and work IDs")
    if args.wake:
        validate("start", payload)
    elif payload is not None:
        workspace.fields(payload, ["source", "observed_at", "answer", "evidence"])
    due = timestamp(args.at).isoformat() if args.at else None
    spec = dict(work=args.work, command="wake" if args.wake else "check", payload=payload, requested_at=due)
    previous = state["events"].get(args.event)
    if previous:
        require(all(previous[k] == v for k, v in spec.items()), "event already queued with different inputs")
        state["duplicates"] += 1
        return {"duplicate": True}
    state["events"][args.event] = dict(spec, due=due or at.isoformat(), done=False)
    return {"duplicate": False}


def assignment(space, name, work, command, payload):
    result = subprocess.run([sys.executable, "-I", "-B", Path(__file__).with_name("assignment.py"),
                             command, space, name, work], input=json.dumps(payload), text=True,
                            capture_output=True, timeout=30)
    require(result.returncode == 0, result.stderr.strip() or "assignment command failed")
    return json.loads(result.stdout)


def reconcile(folder, state, work, result, at):
    receipt = result.get("receipt") or result
    if receipt["status"] == "confirmed":
        previous = state["runs"].setdefault(work, receipt["run"])
        require(previous == receipt["run"], "work produced a different child run")
    question = result.get("question")
    if question and (not result.get("disposition") or result["status"] == "parked"):
        # Store the stable delivery projection. Current disposition is available through assignment status.
        deliver(folder, question["id"], dict(kind="question", **{k: question[k] for k in (
            "id", "work", "owner", "questions", "recommendation", "delivery", "reply_by", "review_at")}))
    missed = []
    decision = (result.get("investigation") or {}).get("decision")
    if decision and decision["branch"] == "fallback":
        missed.append("investigation")
    if (result.get("disposition") or {}).get("origin") == "timeout":
        missed.append("owner-reply")
        deliver(folder, "deadline-" + question["id"], dict(kind="deadline", id=question["id"], work=work,
                delivery=question["delivery"], owner=question["owner"], review_at=question["review_at"]))
    for reason in missed:
        item = {"work": work, "deadline": reason}
        if item not in state["missed"]:
            state["missed"].append(item)
    due = result.get("next_due")
    state["timers"].pop(work, None)
    if due and timestamp(due) > at:
        state["timers"][work] = due
    elif due:
        if result["status"] == "parked":
            deliver(folder, "review-" + question["id"], dict(kind="review", id=question["id"], work=work,
                    delivery=question["delivery"], owner=question["owner"], review_at=due))
        else:
            state["timers"][work] = (at + timedelta(seconds=state["interval"])).isoformat()


def tick(folder, state, args, at):
    require(state["active"], "assignment is manual-only")
    errors = []
    processed = 0
    # One durable acknowledgement per delivery. The assignment's original identity survives
    # a crash between its side effect and this host checkpoint.
    due = [(timestamp(e["due"]), key, e) for key, e in state["events"].items() if not e["done"]]
    due += [(timestamp(when), None, {"work": work, "command": "check", "payload": None})
            for work, when in state["timers"].items()]
    for when, key, event in sorted(due, key=lambda row: row[0]):
        if when > at:
            break
        work = event["work"]
        if key is None:
            # An earlier event from this batch replaced or cancelled this timer.
            current = state["timers"].get(work)
            if current is None or timestamp(current) != when:
                continue
        try:
            state["driver_calls"] += 1
            result = assignment(args.space, args.assignment, work, event["command"], event["payload"])
            reconcile(folder, state, work, result, at)
            if key is not None:
                if event["command"] == "wake" and result["status"] in ("pending", "held", "manual"):
                    event["due"] = (at + timedelta(seconds=state["interval"])).isoformat()
                else:
                    event["done"] = True
            processed += 1
        except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
            errors.append(dict(work=work, error=str(exc)))
        save(folder, state)
    finished = now().isoformat()
    state.update(last_attempt=finished, errors=errors, ticks=state["ticks"] + 1)
    if errors:
        state["failures"] += 1
        state["last_failure"] = {"at": finished, "errors": errors}
    else:
        state["last_success"] = finished
    return dict(processed=processed, **status(state, now()))


def launch_agent(args, state):
    require(state["active"], "activate the host before generating its launch agent")
    return dict(Label=f"local.rigger.{args.space}.{args.assignment}", RunAtLoad=True,
                StartInterval=state["interval"], EnvironmentVariables={"HOME": str(Path.home())},
                ProgramArguments=[sys.executable, "-I", "-B", str(Path(__file__).resolve()), "tick",
                                  args.space, args.assignment])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for name in ("status", "health", "probe", "inbox", "activate", "disable", "enqueue", "tick", "launch-agent"):
        cmd = subs.add_parser(name)
        cmd.add_argument("space")
        cmd.add_argument("assignment")
        if name == "activate":
            cmd.add_argument("--ack", required=True)
            cmd.add_argument("--interval", type=int, default=60, help="launchd interval in seconds")
        if name == "enqueue":
            cmd.add_argument("work")
            cmd.add_argument("event")
            cmd.add_argument("--at", help="offset-aware earliest delivery time")
            cmd.add_argument("--wake", action="store_true", help="deliver a manual wake brief instead of a check")
    args = parser.parse_args()
    require(workspace.identifier(args.assignment), "invalid assignment name")
    base = workspace.space_path(args.space)
    parent = directory(directory(base / "assignments") / args.assignment)
    agreement = read(parent / "agreement.json")
    folder = parent / "scheduling-host"
    reading = args.command in ("status", "health", "inbox", "launch-agent")
    if not reading or folder.exists():
        directory(folder, create=not reading)
    if reading:
        state = load(folder)
        if args.command == "inbox":
            inbox = parent / "owner-inbox"
            return [read(p) for p in sorted(directory(inbox).glob("*.json"))] if inbox.exists() else []
        if args.command == "launch-agent":
            sys.stdout.buffer.write(plistlib.dumps(launch_agent(args, state)))
            return None
        return status(state, now())
    payload = None
    if args.command == "enqueue":
        raw = "" if sys.stdin.isatty() else sys.stdin.read().strip()
        payload = json.loads(raw) if raw else None
    require(agreement.get("owner") == authority.local_owner() and agreement.get("terms"),
            "scheduling requires an activated owner agreement")
    with workspace.control_lock(folder, required=True):
        at = now()
        state = load(folder)
        if args.command == "probe":
            require(not state["active"], "disable the active host before reconfiguration")
            token = secrets.token_hex(16)
            deliver(folder, "probe-" + token, dict(kind="activation", ack=token, at=at.isoformat()))
            state["probe"] = {"token": token, "at": at.isoformat()}
            result = {"channel": "local owner inbox", "status": "awaiting acknowledgement"}
        elif args.command == "activate":
            probe = state.get("probe")
            require(probe and secrets.compare_digest(probe["token"], args.ack)
                    and at < timestamp(probe["at"]) + timedelta(minutes=15), "read the current owner inbox probe")
            require(1 <= args.interval <= 86400, "interval must be between one second and one day")
            receipt = read(mailbox(folder) / ("probe-" + args.ack + ".json"))
            require(receipt["ack"] == args.ack, "notification delivery not verified")
            state.update(active=True, interval=args.interval, activated_at=at.isoformat(), probe=None,
                         last_success=None, errors=[])
            result = status(state, at)
        elif args.command == "disable":
            state.update(active=False, probe=None)
            result = status(state, at)
        elif args.command == "enqueue":
            require(state["active"], "assignment is manual-only")
            result = enqueue(state, args, payload, at)
        else:
            result = tick(folder, state, args, at)
        save(folder, state)
        return result


if __name__ == "__main__":
    try:
        output = main()
        if output is not None:
            print(json.dumps(output))
        if sys.argv[1] == "health" and output["health"] != "healthy":
            sys.exit(1)
    except (ValueError, OSError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Assignment host stopped: {exc}")
