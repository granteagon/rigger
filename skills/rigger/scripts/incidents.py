"""Lifecycle of an outcome spanning reviewed workspace runs. Transitions use the workspace control lock."""
import authority
from bindings import freshness, timestamp
import investigation
from task import directory, history, publish, read, require, text
import workspace


def validate_goal(goal, sources):
    workspace.fields(goal, ["mode", "owner", "signal_source", "source", "metric", "minimum", "max_age_minutes"])
    require(goal["mode"] in ("finite", "maintenance") and text(goal["owner"]), "choose a goal mode and outcome owner")
    require(goal["source"] in sources and goal["signal_source"] in sources and text(goal["metric"]) and type(goal["minimum"]) is int,
            "define a measurable success threshold on an authorized source")
    require(type(goal["max_age_minutes"]) is int and goal["max_age_minutes"] > 0, "define evidence freshness")


def cycle(events):
    """An admitted investigation opens a cycle. Only one can be open at a time."""
    for index in range(len(events) - 1, -1, -1):
        if events[index]["kind"] == "reserve":
            return [e for e in events[index:] if e["kind"] in ("reserve", "offer", "accept", "close")]
    return []


def admission(folder, goal, events, identity):
    active = cycle(events)
    if active:
        if active[-1]["kind"] != "close":
            if active[0]["work"] == identity["work"]:
                return None
            return "an incident already owns this outcome"
        if goal["mode"] == "finite":
            return "finite goal closed"
        if any(e["kind"] == "reserve" and e["work"] == identity["work"] for e in events):
            return "occurrence already handled"
    wait = folder / identity["operation"] / "wait.json"
    if not wait.exists():
        return "commission from a fresh observation"
    state = read(wait)
    observation = state["last_observation"]
    decision = state["decision"]
    if not (decision and decision["branch"] == "yes" and observation and observation["answer"] == "yes"
            and observation["source"] == goal["signal_source"]):
        return "commission from a positive observation on the agreed source"
    rule = {"observed_at": observation["observed_at"], "max_age_minutes": goal["max_age_minutes"]}
    if freshness(rule, investigation.now()) != "current":
        return "incident evidence is stale"
    if active and timestamp(observation["observed_at"]) <= timestamp(active[-1]["at"]):
        return "recurrence needs evidence observed after the previous disposition"
    return None


def disposition(goal, workflow, active):
    status = "watching"
    responsible = workflow
    if active:
        event = active[-1]
        status = {"reserve": "investigating", "offer": "offered", "accept": "accepted",
                  "close": "quiet" if goal["mode"] == "maintenance" else "closed"}[event["kind"]]
        if event["kind"] == "close":
            responsible = None
        elif event["kind"] == "accept":
            responsible = event["target"]
    return {"status": status, "outcome_owner": goal["owner"], "responsible_workflow": responsible}


def access(base, header, reader, spec, revision):
    """The local host supplies its authorized reader. A run ID alone confers no read scope."""
    require(reader == header["selection"]["workflow"], "reader outside this workflow")
    require(workspace.same_layout(base, header["layout"], revision, spec), "incident layout changed")
    workspace.check_knowledge(base, spec, header)
    origin = header.get("incident", {}).get("from_run")
    if origin:
        source = read(workspace.run_folder(origin) / "00000000.json")
        workspace.check_knowledge(base, spec, source)
        require(workspace.same_layout(base, source["layout"], revision, spec)
                and source["selection"]["handoffs"].get(reader) == header["handoff"]["deliverable"],
                "incident route changed")
        folder = directory(directory(base / "assignments") / source["assignment"]["assignment"])
        require(any(e["kind"] == "accept" and e["run"] == header["run"] and e["source"] == origin
                    for e in authority.events(folder)), "receiver acceptance pending")


def close(args, goal, active, prior, data, at):
    if args.command == "dispose":
        workspace.fields(data, ["reason"])
        require(text(data["reason"]), "owner disposition needs a reason")
    else:
        workspace.fields(data, ["source", "metric", "value", "observed_at", "citation"])
        require(data["source"] == goal["source"] and data["metric"] == goal["metric"] and text(data["citation"])
                and type(data["value"]) is int and data["value"] >= goal["minimum"], "success evidence does not meet goal")
    if prior["kind"] == "close":
        require(prior["method"] == args.command and prior["evidence"] == data, "goal already settled differently")
        return None
    if args.command == "settle":
        rule = {"observed_at": data["observed_at"], "max_age_minutes": goal["max_age_minutes"]}
        require(freshness(rule, at) == "current" and timestamp(data["observed_at"]) >= timestamp(active[0]["at"]),
                "success evidence is stale or predates the incident")
    return dict(method=args.command, evidence=data)


def transfer(args, base, folder, agreement, active, spec, revision):
    first, last = active[0], active[-1]
    require(last["kind"] != "close", "incident already settled")
    job = directory(folder / first["operation"])
    receipt = read(job / "receipt.json")
    key = receipt["run"]
    records, _ = history(workspace.run_folder(key), key)
    header = records[0]
    require(header == read(job / "intent.json") and header["assignment"]["operation"] == first["operation"]
            and receipt["work"] == first["work"], "incident source receipt mismatch")
    sender = agreement["workflow"]
    require(args.command != "offer" or args.reader == sender, "only the sender can offer its reviewed work")
    reviewed = next((r for r in records if r["step"] == "reviewed"), {})
    packet = reviewed.get("delivery")
    require(packet and reviewed.get("trace", {}).get("outcome", "ready") == "ready", "review a deliverable for this handoff")
    target = packet["target"]
    workspace.require_unprotected(spec, target)
    require(args.command not in ("accept", "incoming") or args.reader == target, "only the declared receiver can accept")
    access(base, header, sender, spec, revision)
    require(target in header["selection"]["handoffs"], "handoff not declared")
    if last["kind"] == "reserve":
        require(args.command == "offer", "receiver needs an outstanding offer")
        token = workspace.handoff_token(key, target)
        start, _ = workspace.prepare_start(base, header["layout"], spec, target, packet["brief"], token)
        digest = authority.digest(reviewed)
        start.update(incident={"from_run": key, "review": digest},
                     handoff={"from": sender, "deliverable": header["selection"]["handoffs"][target]})
        return {"source": key, "target": target, "review": digest, "delivery": start}
    offer = active[1]
    require(offer["source"] == key and offer["target"] == target and offer["review"] == authority.digest(reviewed),
            "reviewed handoff changed")
    start = offer["delivery"]
    workspace.check_knowledge(base, spec, start)
    if args.command == "offer":
        return None
    if args.command == "incoming":
        return {"brief": start["content"], "deliverable": start["handoff"]["deliverable"]}
    token = workspace.handoff_token(key, target)
    path = directory(base / "runs") / token / "00000000.json"
    if last["kind"] == "accept":
        require(read(directory(path.parent) / path.name) == start, "accepted child mismatch")
        return None
    # Publish the receiver's pinned header and acceptance under one lock. A
    # crash between them leaves an unreadable child that the same offer repairs.
    verdict, _ = authority.authorize(base, folder, agreement, header["assignment"], header["content"])
    require(verdict["status"] == "allowed", "originating assignment cannot dispatch")
    directory(path.parent, create=True)
    if path.exists():
        require(read(path) == start, "conflicting receiver child")
    else:
        publish(path, start)
    return dict(source=key, target=target, run=start["run"])


def command(args, base, folder, agreement, data):
    terms = agreement.get("terms", {})
    require("goal" in terms, "activate an outcome goal first")
    goal, workflow = terms["goal"], agreement["workflow"]
    with workspace.control_lock(base, required=True):
        events = authority.events(folder)
        active = cycle(events)
        summary = disposition(goal, workflow, active)
        revision, spec = workspace.current(base)
        if args.command == "outcome":
            # A disposition is shareable. No evidence, source run or private decision enters this view.
            return summary
        require(workspace.same_layout(base, agreement["layout"], revision, spec), "incident layout changed")
        require(active and args.work == active[0]["work"], "select the current incident occurrence")
        if args.command in ("offer", "incoming", "accept"):
            details = transfer(args, base, folder, agreement, active, spec, revision)
            if args.command == "incoming":
                return dict(summary, **details)
            kind = args.command
        else:
            details = close(args, goal, active, active[-1], data, investigation.now())
            kind = "close"
        if details is not None:
            active.append(authority.append(folder, events, kind, work=args.work, **details))
        result = disposition(goal, workflow, active)
        if args.command == "accept":
            result["run"] = active[-1]["run"]
        return result
