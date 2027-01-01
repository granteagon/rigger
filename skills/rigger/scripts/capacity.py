"""Shared sandbox capacity. Every write and meter effect holds the workspace control lock."""
from datetime import timedelta, timezone
import json
import sys

import authority
import credits
import credit_executor
from bindings import timestamp
import investigation
import sandbox_meter
from task import directory, publish, read, require, text
import workspace


HELP = {
    "set-capacity": "Set the workspace sandbox meter policy from JSON stdin.",
    "capacity": "Read sandbox balances and pending operations.",
    "request": "Queue a sandbox meter request from JSON stdin.",
    "reserve": "Reserve shared and assignment capacity for a queued request.",
    "execute": "Reserve if needed, then recheck authority and run the sandbox meter.",
    "reconcile": "Resolve an unknown effect using the sandbox meter receipt.",
    "appoint-cfo": "Issue a private role token for an existing sandbox credit grant.",
    "verify-case": "Record an owner-verified service recovery case.",
    "credit": "Authorize and execute a sandbox credit using CFO proof on stdin.",
    "credit-status": "Inspect a credit and its balance with CFO proof.",
    "reconcile-credit": "Look up an uncertain sandbox credit by its original identity.",
}


def add_commands(commands):
    for name, description in HELP.items():
        cmd = commands.add_parser(name, help=description)
        cmd.add_argument("space")
        if name not in ("set-capacity", "capacity"):
            cmd.add_argument("assignment")
            if name not in ("appoint-cfo", "verify-case"):
                cmd.add_argument("work")
        if name == "credit":
            cmd.add_argument("--reserve-only", action="store_true")


def period(policy, at):
    start = at.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    if policy["period"] == "day":
        return start, start + timedelta(days=1)
    start = start.replace(day=1)
    return start, (start + timedelta(days=31)).replace(day=1)


def assignment(base, name):
    folder = directory(directory(base / "assignments") / name)
    agreement = read(folder / "agreement.json")
    require(agreement.get("owner") == authority.local_owner() and agreement.get("workspace") == base.name
            and agreement.get("assignment") == name and "terms" in agreement, "activate the assignment first")
    return folder, agreement


def configure(base, policy):
    workspace.fields(policy, ["unit", "period", "limit", "assignments"])
    require(workspace.identifier(policy["unit"]) and policy["period"] in ("day", "month"),
            "choose a unit and UTC day or month")
    require(type(policy["limit"]) is int and policy["limit"] > 0, "invalid shared limit")
    require(workspace.mapping(policy["assignments"]), "select at least one assignment")
    for name, entry in policy["assignments"].items():
        assignment(base, name)
        workspace.fields(entry, ["limit", "priority"])
        require(type(entry["limit"]) is int and entry["limit"] > 0 and type(entry["priority"]) is int,
                "expected a positive assignment limit and integer priority")
    folder = directory(base / "capacity", create=True)
    path = folder / "policy.json"
    if path.exists():
        require(read(path) == policy, "workspace capacity already configured")
    else:
        directory(folder / "meter", create=True)
        directory(folder / "events", create=True)
        publish(path, policy)
    return policy


def load(base):
    folder = directory(base / "capacity")
    policy = read(folder / "policy.json")
    paths = workspace.versions(folder / "events")
    items = {}
    for path in paths:
        event = read(path)
        key = event["operation"]
        if event["status"] == "queued":
            items[key] = event
        else:
            items[key].update(event)
    if paths:
        require(investigation.now() >= timestamp(event["at"]), "clock predates the last capacity event")
    return policy, items, len(paths)


def record(base, index, item, status, at, **details):
    event = dict(operation=item["operation"], status=status, at=at.isoformat(), **details)
    publish(base / "capacity" / "events" / f"{index + 1:08d}.json", event)
    item.update(event)


def balances(policy, items, at):
    start, end = period(policy, at)

    def empty(rule):
        return dict(limit=rule["limit"], reserved=0, settled=0, available=rule["limit"])

    shared = empty(policy)
    individual = {name: empty(rule) for name, rule in policy["assignments"].items()}
    for item in items.values():
        if item["status"] in ("reserved", "unknown"):
            bucket = "reserved"  # Outstanding liability follows the operation across period boundaries.
        elif item["status"] == "settled" and start <= timestamp(item["receipt"]["at"]) < end:
            bucket = "settled"
        else:
            continue
        for account in (shared, individual[item["assignment"]]):
            account[bucket] += item["amount"]
            account["available"] -= item["amount"]
    return dict(unit=policy["unit"], period=policy["period"], start=start.isoformat(), end=end.isoformat(),
                shared=shared, assignments=individual)


def executor(item):
    return credit_executor if "case" in item else sandbox_meter


def check_authority(base, item, at):
    folder, agreement = assignment(base, item["assignment"])
    history = authority.events(folder)
    if authority.paused(authority.events(base)) or authority.paused(history):
        return "paused"
    revision, spec = workspace.current(base)
    if not workspace.same_layout(base, agreement["layout"], revision, spec):
        return "workspace layout changed"
    grant = authority.grants(agreement, history).get(item["grant"])
    if "case" in item:
        reason = credits.check(folder, history, grant, item)
        if reason:
            return reason
    elif not grant or grant["operation"] != "meter-test":
        return "missing or revoked meter grant"
    if timestamp(grant["expires"]) <= at:
        return "expired " + grant["operation"] + " grant"
    if "case" not in item and (grant["unit"] != item["unit"] or item["amount"] > grant["max_amount"]):
        return "outside meter grant"
    if not executor(item).supports(item):
        return "executor cannot enforce this request"
    return None


def request(base, policy, items, index, args, key, payload, at):
    if args.command == "credit":
        workspace.fields(payload, ["grant", "account", "customer", "case", "amount"])
        payload = dict(payload, unit="usd-cents")
    else:
        workspace.fields(payload, ["grant", "unit", "amount"])
    require(workspace.identifier(payload["grant"]) and payload["unit"] == policy["unit"]
            and type(payload["amount"]) is int and payload["amount"] > 0, "invalid grant, unit or amount")
    if key in items:
        require(all(items[key][k] == v for k, v in payload.items()), "operation already has different inputs")
        return items[key]
    item = dict(operation=key, assignment=args.assignment, work=args.work, **payload)
    if args.command == "credit":
        folder, agreement = assignment(base, args.assignment)
        history = authority.events(folder)
        grant = authority.grants(agreement, history).get(item["grant"])
        require(grant and grant["operation"] == "sandbox-credit", "active credit grant required")
        require(all(text(item[k]) for k in ("customer", "case", "account")), "identify case, account and customer")
        item.update(appointment=credits.appointment(history, grant["id"]), revision=authority.digest(grant),
                    timezone=grant["timezone"], monthly_cents=grant["monthly_cents"], case_cents=grant["case_cents"],
                    escalate_to=grant["escalate_to"])
    reason = check_authority(base, item, at)
    require(not reason, reason)
    details = {k: v for k, v in item.items() if k != "operation"}
    record(base, index, item, "queued", at, **details)
    return item


def deferred_items(base, policy, items, totals, at):
    """Allocate the free balance virtually in priority order, then FIFO within a priority."""
    rules = policy["assignments"]
    pending = [i for i in items.values() if i["status"] == "queued"]
    free = totals["shared"]["available"]
    available = {k: v["available"] for k, v in totals["assignments"].items()}
    deferred = {}
    projected = items.copy()
    for item in sorted(pending, key=lambda i: -rules[i["assignment"]]["priority"]):
        name, amount = item["assignment"], item["amount"]
        reason = check_authority(base, item, at)
        if not reason and "case" in item:
            reason = credits.limit_reason(item, projected, at)
        if not reason and amount > totals["assignments"][name]["available"]:
            reason = "assignment limit"
        if not reason and amount > totals["shared"]["available"]:
            reason = "shared limit"
        if not reason and (amount > free or amount > available[name]):
            reason = "earlier eligible request"
        if reason:
            review = totals["end"]
            if reason == "monthly grant limit":
                review = credits.allowance(item, projected, at)["grant_resets_at"]
            deferred[item["operation"]] = dict(item, status="deferred", reason=reason, next_review=review)
        else:
            projected[item["operation"]] = dict(item, status="reserved")
            free -= amount
            available[name] -= amount
    return deferred


def reserve(base, policy, items, index, item, at):
    if item["status"] != "queued":
        return item
    totals = balances(policy, items, at)
    deferred = deferred_items(base, policy, items, totals, at)
    if item["operation"] in deferred:
        return deferred[item["operation"]]
    record(base, index, item, "reserved", at)
    return item


def finish(base, index, item, at, receipt):
    if receipt is None:
        record(base, index, item, "failed", at, reason="meter confirmed no effect")
    else:
        require(receipt == executor(item).receipt(item, item["at"]), "reconcile conflicting executor receipt")
        record(base, index, item, "settled", at, receipt=receipt)
    return item


def execute(base, key):
    # Reopen the journal after admission. Pauses and revocations can win this interval.
    with workspace.control_lock(base, required=True):
        policy, items, index = load(base)
        item = items[key]
        if item["status"] != "reserved":
            return item
        at = investigation.now()
        reason = check_authority(base, item, at)
        totals = balances(policy, items, at)
        if reason == "paused":
            return dict(item, status="held", reason=reason)
        if not reason and "case" in item:
            reason = credits.limit_reason(item, items, at)
        individual = totals["assignments"][item["assignment"]]
        if reason or totals["shared"]["available"] < 0 or individual["available"] < 0:
            record(base, index, item, "failed", at, reason=reason or "capacity exceeded")
            return item
        # A crash from here on requires a lookup, even if no receipt was returned.
        record(base, index, item, "unknown", at)
        try:
            receipt = executor(item).consume(base, item)
        except OSError:
            return item
        return finish(base, index + 1, item, at, receipt)


def credit_command(base, args, payload):
    with workspace.control_lock(base, required=True):
        require(workspace.identifier(args.assignment), "invalid assignment name")
        folder, agreement = assignment(base, args.assignment)
        at = investigation.now()
        if args.command in ("appoint-cfo", "verify-case"):
            return credits.owner_command(folder, agreement, args.command, payload, at)
        policy, items, index = load(base)
        require(args.assignment in policy["assignments"] and text(args.work), "select enrolled assignment and work")
        require(isinstance(payload, dict) and "token" in payload, "CFO proof required")
        key = authority.digest([base.name, args.assignment, "sandbox-credit", args.work])
        item = items.get(key)
        token = payload.pop("token")
        if args.command == "credit":
            credits.authenticate(folder, payload.get("grant"), token)
            request(base, policy, items, index, args, key, payload, at)
            policy, items, index = load(base)
            item = reserve(base, policy, items, index, items[key], at)
            dispatch = item["status"] == "reserved" and not args.reserve_only
        else:
            require(item and not payload, "select an existing credit")
            credits.authenticate(folder, item["grant"], token)
            dispatch = False
            if args.command == "reconcile-credit" and item["status"] == "unknown":
                item = finish(base, index, item, at, credit_executor.lookup(base, item))
            if item["status"] == "queued":
                totals = balances(policy, items, at)
                item = deferred_items(base, policy, items, totals, at).get(key, item)
    if dispatch:
        item = execute(base, key)
    with workspace.control_lock(base, required=True):
        policy, items, _ = load(base)
        credits.authenticate(folder, item["grant"], token)
        at = investigation.now()
        totals = balances(policy, items, at)
        if items[key]["status"] != "queued" and item["status"] != "held":
            item = items[key]
        result = dict(item, **credits.allowance(item, items, at), shared=totals["shared"],
                      assignment_balance=totals["assignments"][args.assignment])
        result.pop("appointment")
        return result


def command(base, args):
    if args.command in ("appoint-cfo", "verify-case", "credit", "credit-status", "reconcile-credit"):
        return credit_command(base, args, json.load(sys.stdin))
    payload = json.load(sys.stdin) if args.command in ("set-capacity", "request") else None
    with workspace.control_lock(base, required=True):
        if args.command == "set-capacity":
            return configure(base, payload)
        policy, items, index = load(base)
        at = investigation.now()
        if args.command == "capacity":
            totals = balances(policy, items, at)
            deferred = deferred_items(base, policy, items, totals, at)
            return dict(totals, policy=policy, operations=[deferred.get(k, v) for k, v in items.items()])
        require(workspace.identifier(args.assignment) and args.assignment in policy["assignments"]
                and text(args.work), "select an enrolled assignment and stable work ID")
        key = authority.digest([base.name, args.assignment, "meter-test", args.work])
        if args.command == "request":
            return request(base, policy, items, index, args, key, payload, at)
        require(key in items, "queue a meter request first")
        item = items[key]
        if args.command == "reconcile":
            if item["status"] == "unknown":
                return finish(base, index, item, at, sandbox_meter.lookup(base, key))
            return item
        result = reserve(base, policy, items, index, item, at)
        if args.command == "reserve" or result["status"] != "reserved":
            return result
    return execute(base, key)
