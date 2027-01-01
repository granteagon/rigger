"""Review a recurring cost against a monthly forecast. All action checks are previews."""
from datetime import timedelta
import json
import sys

import authority
from bindings import timestamp
import capacity
import investigation
from task import directory, publish, read, require, text
import workspace


ACTIONS = ("buy-subscription", "accept-terms", "collect-telemetry", "deploy-instrumentation", "change-prices")
COMMANDS = ("propose-cost", "cost-status", "decide-cost", "invoice", "check-action")


def add_commands(commands):
    for name in COMMANDS:
        cmd = commands.add_parser(name)
        cmd.add_argument("space")
        cmd.add_argument("assignment")
        cmd.add_argument("proposal")
        if name == "check-action":
            cmd.add_argument("action", choices=ACTIONS)


def nonnegative(value):
    return type(value) is int and value >= 0


def validate(plan):
    amounts = ["revenue_cents", "base_cost_cents", "fixed_cents", "unit_cents", "usage", "floor_bps"]
    workspace.fields(plan, amounts + ["owner", "review_hours", "options", "evidence"])
    require(all(nonnegative(plan[k]) for k in amounts) and plan["revenue_cents"] and plan["floor_bps"] <= 10000,
            "use integer cents, positive revenue and a margin floor in basis points")
    require(text(plan["owner"]) and type(plan["review_hours"]) is int and 1 <= plan["review_hours"] <= 8760
            and workspace.strings(plan["options"]) and len(plan["options"]) >= 2, "name owner, review time and options")
    workspace.fields(plan["evidence"], ["forecast", "quote", "usage", "floor"])
    require(all(map(text, plan["evidence"].values())), "cite each economic assumption")


def available(base, name, at):
    policy, items, _ = capacity.load(base)
    require(name in policy["assignments"] and policy["unit"] == "usd-cents" and policy["period"] == "month",
            "enroll procurement in monthly USD cents capacity")
    totals = capacity.balances(policy, items, at)
    return min(totals["shared"]["available"], totals["assignments"][name]["available"])


def assess(plan, usage, budget, invoice=None):
    variable = usage * plan["unit_cents"]
    expected = plan["fixed_cents"] + variable
    total = invoice["total_cents"] if invoice else expected
    revenue = plan["revenue_cents"]
    before = revenue - plan["base_cost_cents"]
    after = before - total
    reasons = []
    if total > budget:
        reasons.append("procurement budget")
    if after * 10000 < revenue * plan["floor_bps"]:
        reasons.append("margin floor")
    return dict(usage=usage, fixed_cents=plan["fixed_cents"], variable_cents=variable, expected_cents=expected,
                cost_cents=total, variance_cents=total - expected, forecast_profit_cents=after,
                before_bps=before * 10000 // revenue, margin_bps=after * 10000 // revenue,
                floor_bps=plan["floor_bps"], available_cents=budget, remaining_cents=budget - total, breaches=reasons)


def check_action(base, folder, agreement, row, action, at):
    history = authority.events(folder)
    reason = None
    if authority.paused(history) or authority.paused(authority.events(base)):
        reason = "paused"
    elif row["status"] != "cleared":
        reason = "strategy review required"
    elif action == "buy-subscription" and row["assessment"]["cost_cents"] > available(base, folder.name, at):
        reason = "procurement budget changed"
    else:
        for grant in authority.grants(agreement, history).values():
            if (grant["operation"] == action and grant["decision"] == row["decision"]
                    and grant["revision"] == row["revision"] and timestamp(grant["expires"]) > at):
                return dict(action=action, status="authorized-preview", grant=grant["id"], executed=False)
        reason = "separate grant required"
    return dict(action=action, status="held", reason=reason, executed=False)


def change(rows, payload, command, budget, decision, at):
    previous = rows[-1] if rows else None
    if command == "propose-cost":
        validate(payload)
        if previous:
            require(rows[0]["plan"] == payload, "proposal already exists with different inputs")
            return None
        plan = payload
        usage = plan["usage"]
    else:
        plan = previous["plan"]
        if command == "invoice":
            workspace.fields(payload, ["id", "usage", "total_cents", "evidence"])
            require(text(payload["id"]) and text(payload["evidence"]) and nonnegative(payload["usage"])
                    and nonnegative(payload["total_cents"]), "invalid invoice observation")
            for row in rows:
                if row.get("invoice", {}).get("id") == payload["id"]:
                    require(row["invoice"] == payload, "invoice identity conflict")
                    return None
            usage = payload["usage"]
        else:
            workspace.fields(payload, ["revision", "option", "usage", "evidence"])
            require(payload["option"] in plan["options"] and nonnegative(payload["usage"]) and text(payload["evidence"]),
                    "select a proposed option and cite the revised usage")
            if previous.get("resolution") == payload:
                return None
            require(payload["revision"] == previous["revision"] and previous["status"] == "held",
                    "review the current open decision")
            usage = payload["usage"]
    invoice = payload if command == "invoice" else None
    assessment = assess(plan, usage, budget, invoice)
    prior_hold = previous and previous["status"] == "held"
    held = bool(assessment["breaches"] or (prior_hold and invoice))
    row = dict(decision=decision, plan=plan, assessment=assessment, at=at.isoformat(),
               status="held" if held else "cleared", generation=previous["generation"] if previous else 0,
               due=None, approved_usage=previous["approved_usage"] if previous else usage)
    if held:
        if prior_hold:
            row["due"] = previous["due"]
        else:
            row["generation"] += 1
            row["due"] = (at + timedelta(hours=plan["review_hours"])).isoformat()
    if invoice:
        row["invoice"] = invoice
        row["usage_delta"] = usage - row["approved_usage"]
        row["cost_delta_cents"] = assessment["cost_cents"] - (plan["fixed_cents"] + row["approved_usage"] * plan["unit_cents"])
    if command == "decide-cost":
        row["resolution"] = payload
        if not held:
            row["approved_usage"] = usage
    row["revision"] = authority.digest(row)
    return row


def command(base, args):
    require(workspace.identifier(args.assignment) and workspace.identifier(args.proposal), "invalid cost scope")
    payload = None if args.command in ("cost-status", "check-action") else json.load(sys.stdin)
    with workspace.control_lock(base, required=True):
        folder, agreement = capacity.assignment(base, args.assignment)
        revision, spec = workspace.current(base)
        require(workspace.same_layout(base, agreement["layout"], revision, spec), "workspace layout changed")
        create = args.command == "propose-cost"
        journal = directory(directory(folder / "costs", create) / args.proposal, create)
        rows = [read(p) for p in workspace.versions(journal)]
        require(create or rows, "propose the cost first")
        at = investigation.now()
        if args.command == "cost-status":
            return rows[-1]
        if args.command == "check-action":
            return check_action(base, folder, agreement, rows[-1], args.action, at)
        decision = authority.digest([base.name, args.assignment, args.proposal])
        row = change(rows, payload, args.command, available(base, folder.name, at), decision, at)
        if row is None:
            return rows[-1]
        publish(journal / f"{len(rows)+1:08d}.json", row)
        return row


def open_decisions(base, reader, cutoff, revision, spec):
    root = base / "assignments"
    if not root.exists():
        return []
    result = []
    for folder in sorted(directory(root).iterdir()):
        if not workspace.identifier(folder.name) or not (directory(folder) / "costs").exists():
            continue
        agreement = read(folder / "agreement.json")
        if agreement["workflow"] != reader or not workspace.same_layout(base, agreement["layout"], revision, spec):
            continue
        for journal in sorted(directory(folder / "costs").iterdir()):
            rows = [read(path) for path in workspace.versions(journal)]
            row = next((r for r in reversed(rows) if timestamp(r["at"]) <= cutoff), None)
            if row and row["status"] == "held":
                result.append(dict(assignment=folder.name, proposal=journal.name, decision=row["decision"],
                                   revision=row["revision"], generation=row["generation"], due=row["due"],
                                   owner=row["plan"]["owner"], options=row["plan"]["options"],
                                   overdue=timestamp(row["due"]) <= cutoff, assessment=row["assessment"]))
    return result
