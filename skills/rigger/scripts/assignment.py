"""Create, manually wake or inspect a private workspace standing assignment."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import authority
import capacity
import economics
import investigation
import incidents
import owner_questions
import workspace
from task import ID, directory, publish, read, require, text, validate


def publish_once(path, value):
    """Concurrent publishers all observe the winner of the atomic file creation."""
    try:
        publish(path, value)
    except FileExistsError:
        return read(path)
    return value


def reservation_for(folder, work):
    return next((e for e in authority.events(folder) if e["kind"] == "reserve" and e["work"] == work), None)


def advance(base, agreement, job, decision, brief,
            reason="Owner supplied this ready item for the assigned workflow", decision_topic=None, basis=None):
    waking = brief is not None
    intent_path = job / "intent.json"
    if intent_path.exists():
        start = read(intent_path)
    elif waking:
        with workspace.control_lock(base, required="terms" in agreement):
            verdict, current = authority.authorize(base, job.parent, agreement, decision, brief)
            if verdict["status"] != "allowed":
                return dict(decision, **verdict)
        proposed, view = workspace.prepare_start(base, agreement["layout"], current, agreement["workflow"], brief)
        if decision_topic and basis != {r["id"]: r["revision"] for r in view["decisions"]
                                        if r["subject"] == decision_topic}:
            return dict(decision, status="held", reason="Approved decision changed; reconcile the held work")
        with workspace.control_lock(base, required="terms" in agreement):
            verdict, _ = authority.authorize(base, job.parent, agreement, decision, brief, reserve=True)
            if verdict["status"] != "allowed":
                return dict(decision, **verdict)
            if "terms" in agreement:
                terms = agreement["terms"]
                proposed["forecast"] = dict(predicted_effect=terms["outcome"],
                                            owner=terms.get("goal", {}).get("owner", proposed["selection"]["owner"]))
            if "goal" in agreement.get("terms", {}):
                proposed["incident"] = {}
            proposed["assignment"] = dict(decision, reason=reason)
            if "grant" in verdict:
                proposed["assignment"].update(grant=verdict["grant"], agreement=authority.digest(agreement))
            start = publish_once(intent_path, proposed)
    else:
        # Admission can survive a crash just before publication of the child intent.
        if "terms" in agreement:
            reservation = reservation_for(job.parent, decision["work"])
            if reservation:
                return dict(decision, status="pending", grant=reservation["grant"],
                            reason="Admission recorded. Replay the original brief to recheck authority.")
        return dict(decision, status="unseen")

    recorded = start["assignment"]
    require(all(recorded.get(k) == v for k, v in decision.items()) and text(recorded.get("reason"))
            and start["selection"]["workflow"] == agreement["workflow"]
            and start["layout"] == agreement["layout"], "assignment intent mismatch")
    require(not waking or start["content"] == brief, "work identity already has different inputs")
    key = start["run"]
    space, token = key.split("/")
    require(space == base.name and re.fullmatch(ID, token), "invalid intended child")
    child = directory(base / "runs") / token
    receipt = dict(recorded, run=key, status="confirmed")
    receipt_path = job / "receipt.json"
    if receipt_path.exists():
        require(read(receipt_path) == receipt, "reconcile the mismatched assignment receipt")
        require(read(directory(child) / "00000000.json") == start, "reconcile the confirmed child")
        return receipt
    if not waking:
        if not (child / "00000000.json").exists():
            verdict, _ = authority.authorize(base, job.parent, agreement, decision, start["content"])
            if verdict["status"] != "allowed":
                return dict(receipt, **verdict)
        return dict(receipt, status="pending")

    # Only this section can perform a new effect. Control changes serialize with
    # header publication. An already applied effect only needs its receipt repaired.
    with workspace.control_lock(base, required="terms" in agreement):
        header = child / "00000000.json"
        existing = None
        if child.exists():
            directory(child)
            if header.exists():
                try:
                    existing = read(header)
                except (ValueError, OSError) as exc:
                    raise ValueError(f"reconcile the unreadable child header for {key}: {exc}") from exc
                require(existing == start, "reconcile the conflicting child header")
        if existing is None:
            workspace.check_knowledge(base, workspace.current(base)[1], start)
            verdict, _ = authority.authorize(base, job.parent, agreement, decision, brief)
            if verdict["status"] != "allowed":
                return dict(recorded, **verdict)
            if "terms" in agreement:
                require(verdict["reserved"] and verdict["grant"] == recorded.get("grant")
                        and recorded.get("agreement") == authority.digest(agreement), "reconcile the grant reservation")
            directory(child, create=True)
            require(publish_once(header, start) == start, "reconcile the conflicting child header")
    require(publish_once(receipt_path, receipt) == receipt, "reconcile the conflicting receipt")
    return receipt


@contextmanager
def item_lock(job, command):
    try:
        import fcntl
    except ImportError:
        # Existing manual assignments used atomic file creation alone in #25.
        require(command in ("wake", "status") and not (job / "wait.json").exists(),
                "investigations require local filesystem locking")
        yield
        return
    fd = os.open(job, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_SH if command == "status" else fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def item_command(args, base, agreement, folder, spec, payload):
    require(text(args.work), "supply a stable ready item identity")
    identity = {"workspace": base.name, "assignment": folder.name, "work": args.work}
    operation = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    identity["operation"] = operation
    job = folder / operation
    command = args.command
    if command == "status" and not job.exists():
        return dict(identity, status="unseen")
    directory(job, create=command in ("wake", "wait"))
    with item_lock(job, command):
        path = job / "wait.json"
        if command == "wait":
            if not path.exists():
                require(not (job / "intent.json").exists(), "work was already dispatched")
                require(not reservation_for(folder, args.work), "work already reserved, retry the original wake")
            resources = spec["workflows"][agreement["workflow"]].get("uses", {})
            if "terms" in agreement:
                resources = set(resources).intersection(agreement["terms"]["sources"])
            state = investigation.register(path, payload, resources, agreement.get("terms", {}).get("decision_topics"))
        elif path.exists():
            require(command != "wake", "use check for a registered wait")
            state = read(path)
        else:
            require(command in ("wake", "status"), "register a wait first")
            return advance(base, agreement, job, identity, payload)

        if command == "extend":
            factory = spec["workflows"][agreement["workflow"]]["factory"]
            investigation.extend(path, state, payload, investigation.now(), spec["factories"][factory]["owner"])
        elif command == "check":
            if payload is not None:
                workspace.fields(payload, ["source", "observed_at", "answer", "evidence"])
            investigation.check(path, state, payload, investigation.now())

        decision = state["decision"]
        due = investigation.deadline(state)
        response = dict(identity, investigation=state, investigation_deadline=due,
                        next_due=None if decision else due)
        if not decision:
            require(command != "reply", "item has no open owner question")
            return dict(response, status="waiting")
        action = state["plan"][decision["branch"]]
        if "ask" in action:
            ask = action["ask"]
            packet, answer = owner_questions.select(base, folder, agreement, state, identity, command, payload)
            response.update(question=packet, disposition=answer)
            if answer is None:
                return dict(response, status="held", next_due=ask["reply_by"], next_decision="owner reply")
            if answer["scope"] == "propose-project":
                response["proposal"] = {"subject": ask["topic"], "value": answer["choice"],
                                        "status": "needs separate owner and audience approval"}
            if answer["choice"] == "park":
                return dict(response, status="parked", next_due=ask["review_at"], next_decision="owner review")
            executing = command in ("reply", "check")
            receipt = advance(base, agreement, job, identity, ask["brief"] if executing else None,
                              answer["note"], decision_topic=ask["topic"], basis=answer["basis"])
            status = "pending" if receipt["status"] == "unseen" else receipt["status"]
            return dict(response, status=status, receipt=receipt,
                        next_due=answer["at"] if status == "pending" else None,
                        next_decision="workflow review" if status == "confirmed" else receipt.get("reason", "dispatch"))
        require(command != "reply", "item has no open owner question")
        if "defer" in action:
            return dict(response, status="deferred", reason=action["defer"])
        receipt = advance(base, agreement, job, identity, action if command == "check" else None,
                          decision["reason"])
        status = "pending" if receipt["status"] == "unseen" else receipt["status"]
        if status == "pending":
            response["next_due"] = decision["at"]  # A host can retry a committed but unfinished decision.
        return dict(response, receipt=receipt, status=status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capacity.add_commands(commands)
    economics.add_commands(commands)
    for name in ("create", "wake", "status", "wait", "check", "extend", "reply"):
        command = commands.add_parser(name)
        command.add_argument("space")
        command.add_argument("assignment")
        command.add_argument("workflow" if name == "create" else "work")
        if name == "wake":
            command.add_argument("--operation", default="start-run")
    for name in ("rehearse", "activate"):
        cmd = commands.add_parser(name)
        cmd.add_argument("space")
        cmd.add_argument("assignment")
        cmd.add_argument("workflow")
        if name == "activate":
            cmd.add_argument("--approve", required=True)
    for name in ("pause", "resume", "controls", "grant", "revoke", "questions"):
        cmd = commands.add_parser(name)
        cmd.add_argument("space")
        if name in ("pause", "resume", "controls"):
            cmd.add_argument("assignment", nargs="?")
        else:
            cmd.add_argument("assignment")
        if name == "revoke":
            cmd.add_argument("grant_id")
    for name in ("outcome", "offer", "incoming", "accept", "settle", "dispose"):
        cmd = commands.add_parser(name)
        cmd.add_argument("space")
        cmd.add_argument("assignment")
        if name != "outcome":
            cmd.add_argument("work")
        if name in ("offer", "incoming", "accept"):
            cmd.add_argument("--reader", required=True)
    args = parser.parse_args()
    base = workspace.space_path(args.space)
    if args.command in capacity.HELP:
        return capacity.command(base, args)
    if args.command in economics.COMMANDS:
        return economics.command(base, args)
    require(args.assignment is None or workspace.identifier(args.assignment), "invalid assignment name")
    revision, spec = workspace.current(base)
    if args.assignment is None:
        with workspace.control_lock(base, required=True):
            if args.command == "controls":
                history = authority.events(base)
                return {"paused": authority.paused(history), "revision": len(history), "history": history}
            return authority.change(base, args.command)
    if args.command in ("rehearse", "activate"):
        terms = json.load(sys.stdin)
        with workspace.control_lock(base, required=True):
            revision, spec = workspace.current(base)
            agreement = authority.agreement_for(base, args.assignment, revision, spec, args.workflow, terms)
            preview = authority.preview(base, agreement, spec)
            if args.command == "rehearse":
                return preview
            require(args.approve == preview["digest"], "rehearse and approve the current agreement digest")
            folder = directory(directory(base / "assignments", create=True) / args.assignment, create=True)
            require(publish_once(folder / "agreement.json", agreement) == agreement,
                    "assignment already has a different agreement")
            return {"active": True, "digest": preview["digest"]}
    creating = args.command == "create"
    if creating:
        require(args.workflow in spec["workflows"], "unknown workflow")
        workspace.require_unprotected(spec, args.workflow)
    root = directory(base / "assignments", create=creating)
    folder = directory(root / args.assignment, create=creating)
    path = folder / "agreement.json"
    if creating:
        agreement = {"workflow": args.workflow, "layout": revision}
        require(publish_once(path, agreement) == agreement, "assignment already has a different agreement")
        return dict(agreement, workspace=args.space, assignment=args.assignment)
    agreement = read(path)
    if "version" in agreement:
        require(agreement["version"] == 1 and agreement["workspace"] == base.name
                and agreement["assignment"] == folder.name and agreement["owner"] == authority.local_owner(),
                "agreement belongs to a different workspace, assignment or local owner")
    if args.command in ("outcome", "offer", "incoming", "accept", "settle", "dispose"):
        payload = json.load(sys.stdin) if args.command in ("settle", "dispose") else None
        return incidents.command(args, base, folder, agreement, payload)
    if args.command in ("pause", "resume", "controls", "grant", "revoke"):
        payload = json.load(sys.stdin) if args.command == "grant" else getattr(args, "grant_id", None)
        with workspace.control_lock(base, required=True):
            if args.command == "controls":
                history = authority.events(folder)
                import assignment_host
                host = assignment_host.status(assignment_host.load(folder / "scheduling-host"), investigation.now())
                return {"agreement": agreement, "history": history, "revision": len(history), "scheduling": host["mode"],
                        "paused": authority.paused(history),
                        "workspace_paused": authority.paused(authority.events(base))}
            if args.command == "grant":
                revision, spec = workspace.current(base)
                require(workspace.same_layout(base, agreement["layout"], revision, spec), "workspace layout changed")
            return authority.change(folder, args.command, agreement, payload)
    if args.command == "questions":
        with workspace.control_lock(base, required=True):
            revision, spec = workspace.current(base)
            require(workspace.same_layout(base, agreement["layout"], revision, spec), "workspace layout changed")
            return owner_questions.inbox(folder)
    require(workspace.same_layout(base, agreement["layout"], revision, spec),
            "workspace layout changed, reconcile the assignment before access")
    if args.command == "wake" and args.operation != "start-run":
        verdict = authority.evaluate(agreement, [], False, args.work, None, args.operation, at=investigation.now())
        return dict(verdict, operation=args.operation, escalate_to=agreement.get("terms", {}).get("escalate_to"))
    payload = None
    if args.command == "check":
        raw = "" if sys.stdin.isatty() else sys.stdin.read().strip()
        payload = json.loads(raw) if raw else None
    elif args.command != "status":
        payload = json.load(sys.stdin)
    if args.command == "wake":
        validate("start", payload)
    return item_command(args, base, agreement, folder, spec, payload)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, RuntimeError, OverflowError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Assignment stopped: {exc}")
