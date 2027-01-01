"""Owner-verified support cases and scoped CFO appointments for sandbox credits."""
from datetime import timedelta
import secrets
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import authority
from bindings import timestamp
from task import directory, publish, read, require, text
import workspace


def validate(grant, common, sources):
    workspace.fields(grant, common + ["role", "account", "source", "monthly_cents", "case_cents",
                                      "timezone", "escalate_to", "eligibility"])
    require(grant["role"] == "cfo" and grant["eligibility"] == "verified-service-recovery"
            and workspace.identifier(grant["account"]) and grant["source"] in sources
            and text(grant["escalate_to"]), "select CFO, account, verified service recovery and escalation owner")
    require(all(type(grant[k]) is int and grant[k] > 0 for k in ("case_cents", "monthly_cents")),
            "set positive case and monthly limits in USD cents")
    require(text(grant["timezone"]), "select a calendar timezone")
    try:
        ZoneInfo(grant["timezone"])
    except ZoneInfoNotFoundError:
        raise ValueError("unknown calendar timezone") from None


def case_path(folder, account, case):
    return folder / "support-cases" / (authority.digest([account, case]) + ".json")


def owner_command(folder, agreement, command, payload, at):
    revision, spec = workspace.current(folder.parent.parent)
    flow = agreement["workflow"]
    require(workspace.same_layout(folder.parent.parent, agreement["layout"], revision, spec)
            and "cfo" in workspace.bindings(spec, spec["workflows"][flow]), "workflow needs an appointed CFO role")
    if command == "appoint-cfo":
        workspace.fields(payload, ["grant"])
        history = authority.events(folder)
        grant = authority.grants(agreement, history).get(payload["grant"])
        require(grant and grant["operation"] == "sandbox-credit" and timestamp(grant["expires"]) > at,
                "select an active sandbox credit grant")
        token = secrets.token_hex(32)
        authority.append(folder, history, "appoint", grant=grant["id"], proof=authority.digest(token))
        return dict(token=token, principal=grant["principal"], role="cfo", revision=authority.digest(grant))
    workspace.fields(payload, ["case", "customer", "account", "source", "evidence", "eligibility"])
    require(all(map(text, payload.values())) and payload["source"] in agreement["terms"]["sources"]
            and payload["eligibility"] == "verified-service-recovery", "verify the case against an approved source")
    directory(folder / "support-cases", create=True)
    path = case_path(folder, payload["account"], payload["case"])
    if path.exists():
        require(read(path) == payload, "conflicting support case")
    else:
        publish(path, payload)
    return {"verified": payload["case"]}


def appointment(history, grant):
    return next((e["proof"] for e in reversed(history) if e["kind"] == "appoint" and e["grant"] == grant), None)


def authenticate(folder, grant, token):
    proof = appointment(authority.events(folder), grant)
    require(text(token) and proof and secrets.compare_digest(proof, authority.digest(token)),
            "authenticate the appointed CFO for this assignment and grant")
    return proof


def check(folder, history, grant, item):
    if not grant or grant["operation"] != "sandbox-credit" or authority.digest(grant) != item["revision"]:
        return "missing or revoked credit grant"
    if appointment(history, grant["id"]) != item["appointment"]:
        return "CFO appointment changed"
    if grant["account"] != item["account"]:
        return "wrong billing account"
    path = case_path(folder, item["account"], item["case"])
    if not path.exists():
        return "no verified support case"
    case = read(directory(path.parent) / path.name)
    if (case["customer"] != item["customer"] or case["source"] != grant["source"]
            or case["eligibility"] != grant["eligibility"]):
        return "ineligible customer or case"
    return None


def allowance(item, items, at):
    """Pending effects count across months. Case limits last for the whole case."""
    zone = ZoneInfo(item["timezone"])
    month = at.astimezone(zone).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly = item["monthly_cents"]
    case = item["case_cents"]
    for other in items.values():
        if other.get("account") != item["account"] or other["status"] not in ("reserved", "unknown", "settled"):
            continue
        if other["case"] == item["case"]:
            case -= other["amount"]
        if other["assignment"] == item["assignment"] and other["revision"] == item["revision"]:
            if other["status"] != "settled" or timestamp(other["receipt"]["at"]) >= month:
                monthly -= other["amount"]
    return dict(monthly_remaining_cents=monthly, case_remaining_cents=case,
                grant_resets_at=(month + timedelta(days=31)).replace(day=1).isoformat())


def limit_reason(item, items, at):
    balance = allowance(item, items, at)
    additional = 0 if item["status"] == "reserved" else item["amount"]
    if additional > balance["case_remaining_cents"]:
        return "case limit"
    if additional > balance["monthly_remaining_cents"]:
        return "monthly grant limit"
    return None
