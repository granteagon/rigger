"""Rehearse installed starters with synthetic data. No external actions or writes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blotter
import campaign
import release_review
import settlements
from bindings import freshness, timestamp
from blueprint import activity_roles, compose, portable, unique, validate
from setup import ROOT, catalog, expand, manifest
from task import require, text
from workspace import fields, identifier, strings

REHEARSALS = {"settlements": settlements, "campaign": campaign,
              "consumer-contract": release_review, "paper-ledger": blotter}

BASE = ["schema", "blueprint", "version", "synthetic", "authority", "sources",
        "needs_permission", "rule", "records", "expected"]


def age(at, observed, minutes):
    return freshness({"observed_at": observed, "max_age_minutes": minutes}, at)


def shortlist(data, *, strict=True):
    weather = "forecast" in data
    fields(data, BASE + ["metric", "limit"] + (["as_of", "forecast", "max_age_minutes"] if weather else []))
    require(data["rule"] in ("at-most", "at-least") and type(data["limit"]) is int
            and text(data["metric"]), "invalid comparison")
    if weather:
        forecast = data["forecast"]
        fields(forecast, ["frost", "observed_at"])
        require(type(forecast["frost"]) is bool, "invalid forecast")
        at, minutes = timestamp(data["as_of"]), data["max_age_minutes"]
        outlook = age(at, forecast["observed_at"], minutes)
    selected, holds = [], {}
    for row in data["records"]:
        fields(row, ["item", "value"] + (["observed_at"] if weather else []))
        item, value = row["item"], row["value"]
        require(type(value) is int, "expected an integer observation")
        if strict and data["metric"].strip().casefold() in ("failed checks", "open review findings", "minutes",
                                                 "qualified replies", "interviews", "microns"):
            require(value >= 0, "expected a nonnegative observation")
        if weather:
            status = age(at, row["observed_at"], minutes)
            if outlook != "current" or status != "current":
                holds[item] = ("forecast " + outlook if outlook != "current" else "reading " + status)
                holds[item] += " — request an updated observation"
                continue
            if not forecast["frost"]:
                holds[item] = "no frost forecast"
                continue
        if (value <= data["limit"] if data["rule"] == "at-most" else value >= data["limit"]):
            selected.append(item)
        else:
            holds[item] = f'{value} {data["metric"]} outside {data["rule"]} {data["limit"]}'
    return selected, holds


def packing(data):
    fields(data, BASE)
    counts, holds = Counter(), {}
    for row in data["records"]:
        fields(row, ["item", "size", "color", "status"])
        require(all(map(text, row.values())) and row["status"] in ("paid", "unpaid", "shipped", "cancelled"),
                "unknown order status or variant")
        if row["status"] == "paid":
            counts[row["size"], row["color"]] += 1
        else:
            holds[row["item"]] = row["status"]
    return [f"{size} {color} × {n}" for (size, color), n in counts.items()], holds


def replies(data):
    fields(data, BASE + ["window_days"])
    window = data["window_days"]
    require(type(window) is int and window > 0, "invalid returns window")
    drafts, holds = [], {}
    for row in data["records"]:
        fields(row, ["item", "days", "unworn"])
        item, days = row["item"], row["days"]
        require(type(row["unworn"]) is bool and (days is None or type(days) is int and days >= 0),
                "invalid return details")
        if days is None:
            holds[item] = "request purchase date"
        elif not row["unworn"] or days > window:
            holds[item] = f"review condition and {window} day policy with owner"
        else:
            drafts.append(f"{item} — Your unworn item is within our {window} day return window.")
    return drafts, holds


def rehearse(plan, data, *, compatible=True):
    validate(plan, compatible=compatible)
    portable(data)
    fields(data, BASE, ["metric", "limit", "as_of", "forecast", "max_age_minutes", "window_days"])
    require(type(data["schema"]) is int and data["schema"] == 1 and data["synthetic"] is True
            and data["authority"] == "draft-only",
            "require synthetic, draft-only examples with a permission boundary")
    boundary = data["needs_permission"]
    fields(boundary, ["approver", "action"])
    require(all(map(identifier, boundary.values())), "identify the approver and action")
    require(data["blueprint"] == plan["id"] and data["version"] == plan["version"]
            and strings(data["sources"]) and set(data["sources"]) == set(plan["sources"]),
            "fixture does not match the Blueprint")
    rows = data["records"]
    require(isinstance(rows, list) and 1 <= len(rows) <= 100 and all(isinstance(r, dict) for r in rows)
            and strings([r.get("item") for r in rows]), "expected distinct synthetic items")
    require(text(data["rule"]), "expected a rule name")
    if data["rule"] in REHEARSALS:
        fields(data, BASE)
        # Older library entries must stay readable for replacement or removal.
        options = {"strict": compatible} if data["rule"] == "campaign" else {}
        result = REHEARSALS[data["rule"]].rehearsal(data, **options)
        return {"id": plan["id"], "task": plan["examples"][0], **result, "simulated": True,
                "needs_permission": {"approval_required": True, **boundary}, "action_authorized": False}
    if data["rule"] == "activity-plan":
        fields(data, BASE)
        selected, holds = [], {}
        for row in rows:
            fields(row, ["item", "activities"])
            roles = activity_roles(plan, row["activities"])
            if roles:
                selected.append({"item": row["item"], "roles": roles})
            else:
                holds[row["item"]] = "No matching activity. Leave this task outside the plan."
        require(selected, "include a matching activity and a held case")
    elif data["rule"] == "packing":
        selected, holds = packing(data)
    elif data["rule"] == "customer-care":
        selected, holds = replies(data)
    else:
        selected, holds = shortlist(data, strict=compatible)
    require((data["rule"] == "activity-plan" or strings(data["expected"]))
            and selected == data["expected"] and holds,
            "check the expected draft and include a held case")
    first = {"draft": selected, "held": list(holds)}
    return {"id": plan["id"], "task": plan["examples"][0], "first": first,
            "simulated_approval": "Show why each item was held in the next draft of this example only.",
            "later": {"draft": selected, "hold_reasons": holds}, "needs_permission": {
                "approval_required": True, **boundary},
            "action_authorized": False}


def run(names):
    keys = expand(names)
    plans = [manifest(key) for key in keys]
    report, _ = compose({"blueprints": plans,
                         "skills": {role: "fixture-reader" for p in plans for role in p["required"]},
                         "connections": sorted({s for p in plans for s in p["sources"]})}, None)
    require(report["ready"], "starters cannot be composed together")
    results = []
    for key, plan in zip(keys, plans):
        path = ROOT / "fixtures" / (key + ".json")
        require(not path.is_symlink(), "unexpected fixture link")
        results.append(rehearse(plan, json.loads(path.read_bytes(), object_pairs_hook=unique)))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("starters", nargs="+")
    args = parser.parse_args()
    try:
        names = args.starters
        results = {name: run([name]) for name in catalog()} if names == ["all"] else run(names)
        print(json.dumps(results, ensure_ascii=False, indent=2))
    except (ValueError, RuntimeError, OverflowError, OSError) as exc:
        sys.exit(f"Example stopped: {exc}")
