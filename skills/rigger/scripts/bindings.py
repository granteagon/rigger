"""Check supplied source records offline. No readers, network or action dispatch."""
from datetime import datetime
import json
import sys

FIELDS = {"question", "source", "reader", "scope", "freshness", "conflict", "state", "evidence"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def timestamp(value):
    require(text(value), "expected a timestamp")
    result = datetime.fromisoformat(value.removesuffix("Z") + ("+00:00" if value.endswith("Z") else ""))
    require(result.tzinfo is not None, "timestamps need a UTC offset")
    return result


def freshness(rule, as_of):
    if rule == "unknown":
        return "unknown"
    require(isinstance(rule, dict), "expected a revision or observation")
    if set(rule) == {"revision", "required"}:
        require(all(map(text, rule.values())), "missing reference revision")
        return "current" if rule["revision"] == rule["required"] else "wrong revision"
    require(set(rule) == {"observed_at", "max_age_minutes"}, "invalid freshness rule")
    limit = rule["max_age_minutes"]
    require(type(limit) is int and limit > 0, "expected a positive age limit in minutes")
    age = (as_of - timestamp(rule["observed_at"])).total_seconds()
    if age < 0:
        return "future"
    return "current" if age <= limit * 60 else "stale"


def assess(packet, sources=None):
    """Recompute every status from the recorded assessment time and inputs."""
    require(isinstance(packet, dict) and set(packet) == {"as_of", "bindings"},
            "expected as_of and bindings")
    at = timestamp(packet["as_of"])
    rows = packet["bindings"]
    require(isinstance(rows, list) and rows, "missing bindings")
    checks = []
    for row in rows:
        require(isinstance(row, dict) and set(row) == FIELDS, "unexpected or missing binding fields")
        require(all(text(row[name]) for name in FIELDS - {"freshness"}), "empty binding field")
        require(row["state"] in ("observed", "unavailable", "disputed"), "invalid source state")
        age = freshness(row["freshness"], at)
        usable = age == "current" and row["state"] == "observed"
        checks.append({"source": row["source"], "question": row["question"],
                       "state": row["state"], "freshness": age,
                       "use": "proposal" if usable else "gap"})
    if sources is not None:
        require({row["source"] for row in rows} == set(sources),
                "cover exactly the sources in this run, including gaps")
    return {"as_of": packet["as_of"], "checks": checks, "action_authorized": False}


if __name__ == "__main__":
    try:
        print(json.dumps(assess(json.load(sys.stdin))))
    except (ValueError, OverflowError) as exc:
        sys.exit(f"Source check stopped: {exc}")
