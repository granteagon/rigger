"""Coordinate a bounded consultation. Only the host can actually contact a worker."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coordination_store as store
import knowledge
from blueprint import unique
from participation import plan, ids, validate
from reconciliation import reconcile, validate_result
from task import require, text
from workspace import current, fields, guard, identifier, mapping, protected, space_path


def scope_view(context):
    fields(context, ["space", "workflow", "layout"], ["run", "subject", "read_only"])
    require(type(context.get("read_only", False)) is bool, "invalid consultation scope")
    require(text(context["space"]) and identifier(context["workflow"]) and
            type(context["layout"]) is int, "invalid workspace context")
    base = space_path(context["space"])
    version, spec = current(base)
    require(version == context["layout"], "workspace changed, recheck authority")
    if "run" in context:
        require(text(context["run"]) and context["run"].startswith(base.name + "/")
                and isinstance(context.get("subject"), dict) and not context.get("read_only"),
                "supply the parent run and current subject")
    else:
        require("subject" not in context and (context.get("read_only") or
                not protected(spec, context["workflow"])), "bind a parent run or select a read-only review")
    view = knowledge.recall(spec, knowledge.journal(base)[0], context["workflow"])
    require(not view["conflicts"], "resolve conflicting decisions first")
    return view


def scope_snapshot(context):
    return knowledge.dependencies(scope_view(context))


def bind_scope(brief):
    fields(brief, ["plan", "scope", "revision", "inputs"], ["workspace", "capacity", "criteria"])
    if "criteria" in brief:
        require("workspace" in brief and mapping(brief["criteria"]), "select a workspace and jobs")
    if "workspace" in brief:
        return dict(brief, _knowledge=scope_snapshot(brief["workspace"]))
    return brief


def check_scope(brief):
    if "workspace" in brief:
        require(scope_snapshot(brief["workspace"]) == brief.get("_knowledge"),
                "approved decisions changed, recheck the affected work")


def facts(values):
    require(mapping(values) and all(map(text, values.values())), "provide scoped evidence or gaps")


def initial(brief):
    proposal = plan(brief["plan"])
    jobs = proposal["jobs"]
    require(text(brief["scope"]) and text(brief["revision"]), "missing scope or revision")
    inputs = mapping(brief["inputs"])
    require(inputs.keys() == jobs.keys(), "supply separate inputs for every job")
    for values in inputs.values():
        facts(values)
    capacity = brief.get("capacity", {})
    fields(capacity, [], ["parallel", "attempts"])
    require(all(type(v) is int and v >= 0 for v in capacity.values()), "invalid capacity")
    return dict(decision=proposal["decision"], scope=brief["scope"], revision=brief["revision"],
                roster=brief["plan"]["specialists"], revisions=[brief["revision"]],
                jobs=jobs, inputs=deepcopy(inputs), index=0, paused=False, attempts=0,
                capacity=capacity, assignments=[], reviews=[], usage=[], qualifications=[], disposition=None)


def unsuitable(state):
    latest = {(q["specialist"], q["capability"]): q["suitable"] for q in state["qualifications"]}
    return {key for key, suitable in latest.items() if not suitable}


def ready(state):
    jobs = state["jobs"]
    busy = {row["specialist"] for row in jobs.values() if row["status"] in ("reserved", "assigned")}
    limits = state["capacity"]
    remaining = limits.get("attempts", 1024) - state["attempts"]
    room = min(limits.get("parallel", len(jobs)) - len(busy), remaining)
    essential = {n for n, row in jobs.items() if not row.get("advisory")}
    for name in reversed(jobs):
        if name in essential:
            essential.update(jobs[name]["after"])
    # Do not spend the last attempt on advice when a required check must wait.
    optional = remaining - sum(jobs[n]["status"] in ("planned", "deferred") for n in essential)
    answer, disallowed = [], unsuitable(state)
    for name in sorted(jobs, key=lambda n: n not in essential):
        row = jobs[name]
        if state["paused"] or len(answer) >= room:
            break
        if name not in essential and optional <= 0:
            continue
        if (row["status"] == "planned" and row["specialist"] not in busy and
                row["capability"] in state["roster"].get(row["specialist"], {}) and
                (row["specialist"], row["capability"]) not in disallowed and
                all(jobs[dep]["status"] == "returned" for dep in row["after"])):
            answer.append(name)
            busy.add(row["specialist"])
            if name not in essential:
                optional -= 1
    return answer


def replan(state, brief, event):
    """Reconsider open jobs only. Never relax exclusions or replace a named reviewer."""
    fields(event, ["op", "specialists", "reason"])
    require(text(event["reason"]), "explain the change in availability")
    roster = deepcopy(mapping(event["specialists"]))
    jobs = state["jobs"]
    require(all(row["status"] not in ("reserved", "assigned") for row in jobs.values()),
            "account for outstanding assignments first")
    request = deepcopy(brief["plan"])
    request["specialists"] = roster
    for person, skill in unsuitable(state):
        if person in roster:
            require(isinstance(roster[person], dict), "invalid qualification evidence")
            roster[person].pop(skill, None)
    # Completed work satisfies its edges but does not qualify its author for
    # new work. Reserve isolated contributors even when their jobs were optional.
    done = {name for name, row in jobs.items() if row["status"] == "returned"}
    past = {jobs[name]["specialist"] for name in done}
    reserved = {jobs[name]["specialist"] for name in done if jobs[name].get("independent")}
    request["exclude"] = sorted(reserved.union(request.get("exclude", [])))
    for name in done:
        del request["needs"][name]
    for task in request["needs"].values():
        task["after"] = [dep for dep in task.get("after", []) if dep not in done]
        if task.get("independent"):
            task["authors"] = sorted(past.union(task.get("authors", [])))
    for name, new in plan(request)["jobs"].items():
        row = jobs[name]
        new["after"] = row["after"]
        if "authors" in row:
            new["authors"] = row["authors"]
        else:
            new.pop("authors", None)
        if "until" in row:
            new["until"] = row["until"]
            new["defer_reason"] = row["defer_reason"]
            if new["status"] == "planned":
                new.update(status="deferred", reason=row["defer_reason"])
        for key in ("question", "pending_review"):
            if key in row:
                new[key] = row[key]
        jobs[name] = new
    state["roster"] = event["specialists"]
    state["disposition"] = None


def refresh(state, event):
    """Carry forward only explicitly unaffected work. Never merge different drafts by accident."""
    jobs = state["jobs"]
    if event["op"] == "correct":
        fields(event, ["op", "revision", "inputs", "reason"])
        require(text(event["revision"]) and event["revision"] not in state["revisions"], "need a new revision")
        changes = mapping(event["inputs"])
        require(changes and changes.keys() <= jobs.keys(), "identify affected jobs")
        for name, values in changes.items():
            facts(values)
            state["inputs"][name] = values
        state["revision"] = event["revision"]
        state["revisions"].append(event["revision"])
        affected = set(changes)
    else:
        fields(event, ["op", "jobs", "question", "reason"])
        affected = ids(event["jobs"])
        require(affected and affected <= jobs.keys() and text(event["question"]), "missing review question")
        require(all(jobs[n]["status"] == "returned" and not jobs[n].get("question") for n in affected),
                "only one focused follow-up per judgment and revision")
    require(text(event["reason"]), "explain why the answer could change")
    for name, row in jobs.items():  # plan emits jobs in dependency order
        if affected.intersection(row["after"]):
            affected.add(name)
    require(all(jobs[n]["status"] not in ("reserved", "assigned") for n in affected),
            "stop or collect affected work before revising")
    for name in sorted(affected):
        previous = jobs[name]
        if previous["status"] == "returned":
            state["reviews"].append(dict(job=name, previous=previous, reason=event["reason"]))
        row = jobs[name] = {key: value for key, value in previous.items()
                            if key not in ("ticket", "worker", "revision", "isolated", "result")}
        if row["status"] == "returned":
            row["status"] = "planned"
            if event["op"] == "reopen":
                row["pending_review"] = previous["result"]
        if event["op"] == "correct":
            row.pop("pending_review", None)
            row.pop("question", None)
        if event["op"] == "reopen" and name in event["jobs"]:
            row["question"] = event["question"]
    state["disposition"] = None


def receipt(row, event):
    require(type(event["ticket"]) is int and event["ticket"] == row.get("ticket"),
            "wrong or superseded assignment")


def transition(state, brief, event):
    require(isinstance(event, dict) and identifier(event.get("op")), "invalid event")
    op, jobs = event["op"], state["jobs"]
    if op == "pause":
        fields(event, ["op", "reason"])
        require(text(event["reason"]) and not state["paused"], "already paused or no reason")
        state["paused"] = event["reason"]
    elif op == "resume":
        fields(event, ["op", "scope", "revision", "rechecked"])
        require(state["paused"] and event["scope"] == state["scope"] and
                event["revision"] == state["revision"] and text(event["rechecked"]),
                "recheck scope, revision, authority and resources before resuming")
        state["paused"] = False
    elif op in ("correct", "reopen"):
        refresh(state, event)
    elif op == "replan":
        replan(state, brief, event)
    elif op == "use":
        fields(event, ["op", "kind", "reference", "effect"])
        require(event["kind"] in ("instructions", "knowledge", "perspective") and
                text(event["reference"]) and text(event["effect"]), "explain actual use")
        if event["kind"] == "knowledge" and "workspace" in brief:
            require(event["reference"] in brief["_knowledge"], "unknown approved decision")
        state["usage"].append(dict(event, revision=state["revision"]))
    elif op == "decide":
        fields(event, ["op", "recommendation", "basis", "remaining", "owner"])
        require(all(text(event[key]) for key in event), "explain disposition and remaining decisions")
        state["disposition"] = dict(event, revision=state["revision"])
    else:
        name = event.get("job")
        require(identifier(name) and name in jobs, "unknown job")
        row = jobs[name]
        status = row["status"]
        if op == "reserve":
            fields(event, ["op", "job", "revision", "access"])
            require(event["revision"] == state["revision"] and text(event["access"]),
                    "recheck revision and authority before dispatch")
            require(name in ready(state), "not ready, paused or over capacity")
            row.update(status="reserved", ticket=state["index"] + 1, revision=state["revision"])
            state["attempts"] += 1
        elif op == "assign":
            required = ["op", "job", "ticket", "worker", "isolated"]
            if "_consultation" in brief:
                required.append("specialist")
            fields(event, required)
            receipt(row, event)
            if "_consultation" in brief:
                require(event["specialist"] == row.get("specialist"),
                        "reviewer changed, start a fresh consultation")
            require(not state["paused"] and status == "reserved" and text(event["worker"])
                    and event["worker"].strip() == event["worker"]
                    and type(event["isolated"]) is bool, "expected a live assignment receipt")
            if row.get("independent") or brief.get("workspace", {}).get("read_only"):
                require(event["isolated"], "independent channel required")
            require(event["worker"] not in row.get("authors", []), "author cannot review own work")
            # A declined or withdrawn recipient has still seen their packet.
            for other in state["assignments"]:
                if other["worker"] == event["worker"]:
                    require(other["specialist"] == row["specialist"] and
                            not (row.get("independent") or other["isolated"] or event["isolated"]),
                            "cannot count one worker as separate contributors")
            row.update(status="assigned", worker=event["worker"], isolated=event["isolated"])
            state["assignments"].append(dict(event, specialist=row["specialist"], revision=row["revision"]))
        elif op == "return":
            fields(event, ["op", "job", "ticket", "worker", "revision", "result"])
            receipt(row, event)
            require(status == "assigned" and row["worker"] == event["worker"] and
                    row["revision"] == event["revision"], "return does not match the assignment")
            validate_result(event["result"])
            row.pop("pending_review", None)
            row.update(status="returned", result=event["result"])
        elif op in ("decline", "unavailable"):
            fields(event, ["op", "job", "reason"], ["ticket"])
            require(text(event["reason"]), "describe the gap")
            if status in ("reserved", "assigned"):
                require("ticket" in event, "identify affected assignment")
                receipt(row, event)
            else:
                require(status == "planned" and "ticket" not in event, "not an outstanding job")
            require(op != "decline" or status == "assigned", "decline needs an actual recipient")
            row.update(status="declined" if op == "decline" else op, reason=event["reason"])
        elif op == "defer":
            fields(event, ["op", "job", "until", "reason"])
            require(status == "planned" and type(event["until"]) is int and event["until"] > 0
                    and text(event["reason"]), "only planned work can be deferred")
            row.update(status="deferred", until=event["until"], reason=event["reason"],
                       defer_reason=event["reason"])
        elif op == "wake":
            fields(event, ["op", "job", "observed"])
            require(not state["paused"] and status == "deferred" and
                    type(event["observed"]) is int and event["observed"] >= row["until"], "not due")
            row["status"] = "planned"
            del row["until"], row["reason"], row["defer_reason"]
        elif op == "assess":
            fields(event, ["op", "job", "ticket", "suitable", "evidence"])
            receipt(row, event)
            require(status == "returned" and type(event["suitable"]) is bool and text(event["evidence"]),
                    "assess a real return with supporting evidence")
            state["qualifications"].append(dict(event, specialist=row["specialist"],
                                                capability=row["capability"], revision=row["revision"]))
        else:
            raise ValueError("unknown coordination action")
        if op != "assess":
            state["disposition"] = None
    state["index"] += 1


def add_criteria(brief, state):
    """Resolve selected job inputs at dispatch, never store the reader values in history."""
    view = scope_view(brief["workspace"])
    require(knowledge.dependencies(view) == brief["_knowledge"], "recheck changed decisions")
    rows = {r["id"]: r for r in view["decisions"]}
    for job, pins in brief["criteria"].items():
        require(job in state["jobs"] and mapping(pins), "select a job and its decisions")
        for key, revision in pins.items():
            require(type(revision) is int and key in rows and rows[key]["revision"] == revision,
                    "use a current decision for this reader")
            label = "project-" + key
            require(label not in state["inputs"][job], "project input already supplied")
            if job in state["packets"]:
                state["packets"][job]["inputs"][label] = f"{key}@{revision} {rows[key]['value']}"


def replay(brief, events):
    state = initial(brief)
    for event in events:
        transition(state, brief, event)
    jobs = state["jobs"]
    state["ready"] = ready(state)
    state["review"] = reconcile(jobs)
    state["holds"] = sorted(name for name, row in jobs.items()
                            if not row.get("advisory") and row["status"] != "returned")
    state["packets"] = {
        name: dict(job=name, ticket=row["ticket"], decision=state["decision"], revision=row["revision"],
                   capability=row["capability"], purpose=row["why"], inputs=dict(state["inputs"][name]),
                   question=row.get("question"), independent=row.get("independent", False))
        for name, row in jobs.items() if row["status"] == "reserved" and not state["paused"]}
    if "criteria" in brief:
        add_criteria(brief, state)
    state["authority"] = "consultation only"
    return state


def dispatch_status(brief, state, event=None, *, scheduled=False):
    """Check live authority outside replay. Past events remain readable after expiry."""
    context = brief.get("workspace", {})
    if context.get("read_only"):
        state["authority"] = "read-only consultation"
        for packet in state["packets"].values():
            packet.update(read_only=True, independent=True)
    if "run" not in context:
        return
    op = (event or {}).get("op")
    committing = op in ("defer", "wake", "reserve", "assign", "resume")
    subject = context["subject"]
    require(subject.get("revision") == state["revision"] and subject.get("scope") == state["scope"],
            "scope or revision differs from the parent subject, start a new review")
    steps = ["assign"]
    if op == "defer":
        steps.append("queue")
    if op == "wake" or scheduled:
        steps.append("execute")
    for step in steps:
        result = guard(context["run"], step, subject, workflow=context["workflow"], preview=not committing)
        if result["outcome"] != "READY":
            require(not committing, json.dumps(result))
            state.update(ready=[], packets={}, preflight=result)
            return
    for packet in state["packets"].values():
        packet["parent_run"] = context["run"]


def agenda(runs):
    """Return due work only for selected records. A clock tick cannot dispatch a review."""
    now = int(time.time())
    require(len(runs) == len(set(runs)), "duplicate run")
    schedule = []
    for run in runs:
        brief, events = store.load(run)
        check_scope(brief)
        state = replay(brief, events)
        dispatch_status(brief, state, scheduled=True)
        for name, row in state["jobs"].items():
            if row["status"] == "deferred":
                schedule.append(dict(run=run, index=state["index"], job=name, until=row["until"],
                                     due=now >= row["until"] and not state["paused"] and "preflight" not in state))
    return sorted(schedule, key=lambda row: row["until"])


def packet():
    raw = sys.stdin.buffer.read(256 * 1024 + 1)
    require(len(raw) <= 256 * 1024, "coordination packet exceeds 256 KiB")
    return json.loads(raw.decode(), object_pairs_hook=unique)


# Only the host can verify membership. A scoped invitation narrows the
# planner's candidates even when availability changes during the review.
CONSULTATIONS = {"consensus": None, "board": "business", "board-decision": "business",
                 "leadership": "leads", "ask-leadership": "leads"}


def preview(data, consultation):
    audience = CONSULTATIONS.get(consultation)
    fields(data, ["brief", "events"] + ([audience] if audience else []))
    require(isinstance(data["events"], list), "expected event list")
    brief = bind_scope(data["brief"])
    if consultation:
        brief["_consultation"] = consultation
        request = brief["plan"]
        validate(request)  # Reject invalid constraints before applying defaults.
        if audience:
            invited = ids(data[audience])
            if "only" in request:
                invited.intersection_update(request["only"])
            request["only"] = sorted(invited)
        else:
            for job in request["needs"].values():
                if not job.get("advisory"):
                    job["independent"] = True
    state = replay(brief, data["events"])
    dispatch_status(brief, state)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    transient = commands.add_parser("preview", allow_abbrev=False)
    transient.add_argument("--consult", choices=CONSULTATIONS, action="append", default=[])
    commands.add_parser("start")
    commands.add_parser("agenda").add_argument("runs", nargs="+")
    for command in ("inspect", "history", "advance"):
        cmd = commands.add_parser(command)
        cmd.add_argument("run")
        if command == "advance":
            cmd.add_argument("index", type=int)
    args = parser.parse_args()
    if args.command == "agenda":
        return agenda(args.runs)
    if args.command == "preview":
        require(len(args.consult) <= 1, "choose a single consultation scope")
        return preview(packet(), args.consult[0] if args.consult else None)
    if args.command == "start":
        brief = bind_scope(packet())
        state = replay(brief, [])
        dispatch_status(brief, state)
        return dict(state, run=store.create(brief))

    brief, events = store.load(args.run)
    check_scope(brief)
    if args.command == "advance":
        require(args.index == len(events), "stale index, inspect before retrying")
        event = packet()
        if isinstance(event, dict) and event.get("op") == "wake":
            fields(event, ["op", "job"])
            event["observed"] = int(time.time())
        state = replay(brief, events + [event])
        check_scope(brief)
        dispatch_status(brief, state, event)
        store.append(args.run, args.index, event)
    else:
        state = replay(brief, events)
        if args.command == "history":
            return dict(run=args.run, brief=brief, events=events)
        dispatch_status(brief, state)
    return dict(state, run=args.run)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        sys.exit(f"Coordination stopped: {exc}")
