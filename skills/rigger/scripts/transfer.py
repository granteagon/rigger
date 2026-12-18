"""Rehearse a public contribution in a disposable home. Never load donor state."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import compose, unique
import contribute
import exchange
from examples import REHEARSALS, rehearse
from task import require
from workspace import fields


def recipient(plan):
    def match(capabilities):
        skills = {key: f"reader-{i}" for i, key in enumerate(capabilities)}
        report, _ = compose({"blueprints": [plan], "skills": skills, "connections": list(plan["sources"])}, None)
        return {k: report[k] for k in ("ready", "reused", "missing_required", "missing_optional", "activations")}

    full = match(plan["required"] + plan["optional"])
    missing = match([])
    fallback = match(plan["required"])
    require(full["ready"] and fallback["ready"] and not missing["ready"]
            and not any(r["activations"] for r in (full, missing, fallback)), "unexpected capability behavior")
    return {"matched": full, "unavailable": missing, "required_only": fallback}


def comparison_check(fixture):
    if fixture["rule"] == "settlements":
        return "Separate repeated notices from distinct settlements."
    if fixture["rule"] in REHEARSALS:
        return REHEARSALS[fixture["rule"]].CHECK
    if fixture["rule"] in ("at-most", "at-least"):
        relation = fixture["rule"].replace("-", " ")
        return f'Keep items with {fixture["metric"]} {relation} {fixture["limit"]}.'
    return "Explain each held item and leave eligible items in the draft."


def contrast(plan, fixture, fresh):
    check = comparison_check(fixture)
    require(check in plan["verification"], "declare the comparison in the outgoing checks")
    fields(fresh, ["records", "expected"])
    sample = dict(fixture, **fresh)
    result = rehearse(plan, sample)
    old = {r["item"] for r in fixture["records"]}
    names = [r["item"] for r in fresh["records"]]
    require(old.isdisjoint(names), "use new synthetic items for the independent check")
    rule = fixture["rule"]
    if rule == "settlements":
        later = result["later"]
        before, after = later["without_check"]["decision"], later["decision"]
        require(before == "unresolved" and after == "refund-review"
                and result["first"]["decision"] == "hold", "show distinct settlements and a negative case")
    elif rule in REHEARSALS:
        before, after = REHEARSALS[rule].contrast(result)
    elif rule in ("at-most", "at-least"):
        before, after = names, result["first"]["draft"]
        require(after and result["first"]["held"], "show a passing case and a counterexample")
    else:
        # Packing and returns already have a Core simulation of the hold-reason technique.
        before, after = result["first"]["held"], result["later"]["hold_reasons"]
        require(result["first"]["draft"] and set(before) == set(after) and all(after.values()),
                "show a reviewed reason for each hold")
    return {"check": check, "without": before, "with": after, "counterexample": result["first"]["held"],
            "simulated": True}


def verify(bundle, fresh, folder):
    exchange.check(bundle)
    require(set(bundle) == {"manifest", "fixture", "credit"}, "supply a complete contribution")
    for key, value in bundle.items():
        (folder / (key + ".json")).write_bytes(exchange.wire(value))
    validated = contribute.check(folder)
    preview = exchange.store("add", bundle, None)
    require(validated["example"] == preview["example"] and not preview["workspace_changed"],
            "contribution and exchange disagree")
    return {"valid": validated["valid"], "capabilities": recipient(bundle["manifest"]),
            "comparison": contrast(bundle["manifest"], bundle["fixture"], fresh)}


if __name__ == "__main__":
    # Only the trusted parent calls this worker. Never write to paths supplied in a packet.
    import tempfile
    try:
        packet = json.load(sys.stdin, object_pairs_hook=unique)
        with tempfile.TemporaryDirectory() as tmp:
            print(json.dumps(verify(packet["bundle"], packet["fresh"], Path(tmp))))
    except (ValueError, OSError, RuntimeError, OverflowError, TypeError, KeyError, AttributeError):
        sys.exit("Invalid contribution, collision or failed comparison.")
