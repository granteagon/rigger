"""Owner-defined waits for a standing assignment. Checks run locally against the host clock."""
from datetime import datetime, timezone
import json

from bindings import freshness, timestamp
from releases import atomic
from task import read, require, text, validate
from workspace import fields


def now():
    return datetime.now(timezone.utc)


def validate_ask(ask, topics, sources):
    fields(ask, ["topic", "brief", "reply_by", "on_timeout", "review_at"])
    require(text(ask["topic"]) and ask["topic"] in topics, "select an owner-approved decision topic")
    validate("start", ask["brief"])
    require(set(ask["brief"]["sources"]) <= set(sources), "decision brief sources exceed the agreement")
    require(ask["on_timeout"] in ("proceed", "park"), "choose a timeout response")
    require(timestamp(ask["reply_by"]) < timestamp(ask["review_at"]), "review must follow reply deadline")


def validate_plan(plan, resources, topics=None):
    fields(plan, ["choice", "event", "observation", "source", "max_age_minutes", "outcome_deadline",
                  "investigation_deadline", "yes", "no", "fallback"])
    require(all(text(plan[k]) for k in ("choice", "event", "observation", "source")),
            "describe the decision, event, cheapest observation and source")
    require(plan["source"] in resources, "source is outside this workflow")
    require(type(plan["max_age_minutes"]) is int and plan["max_age_minutes"] > 0, "invalid freshness limit")
    require(timestamp(plan["investigation_deadline"]) <= timestamp(plan["outcome_deadline"]),
            "investigation deadline exceeds outcome deadline")
    for key in ("yes", "no", "fallback"):
        action = plan[key]
        if key != "fallback" and action == "wait":
            continue
        if isinstance(action, dict) and set(action) == {"ask"}:
            validate_ask(action["ask"], topics or {}, resources)
        elif isinstance(action, dict) and set(action) == {"defer"}:
            require(text(action["defer"]), "supply a reason to defer")
        else:
            validate("start", action)


def deadline(state):
    if state["extensions"]:
        return state["extensions"][-1]["investigation_deadline"]
    return state["plan"]["investigation_deadline"]


def save(path, state):
    atomic(path, json.dumps(state, ensure_ascii=False).encode())


def register(path, plan, resources, topics=None):
    validate_plan(plan, resources, topics)
    if path.exists():
        state = read(path)
        require(state["plan"] == plan, "wait already registered with different inputs")
    else:
        state = {"plan": plan, "extensions": [], "last_check": None, "decision": None,
                 "last_observation": None}
        save(path, state)
    return state


def extend(path, state, request, at, owner):
    fields(request, ["expected_evidence", "arrival", "cost_of_delay", "authority", "investigation_deadline"])
    require(all(text(v) for v in request.values()), "incomplete extension justification")
    require(request["authority"] == owner, "extension requires the selected factory owner")
    if state["extensions"] and state["extensions"][-1] == request:
        return
    require(not state["last_check"] or at >= timestamp(state["last_check"]), "clock predates the last check")
    due = timestamp(deadline(state))
    latest = timestamp(request["investigation_deadline"])
    require(not state["decision"] and at < due < latest <= timestamp(state["plan"]["outcome_deadline"]),
            "extend an open investigation before it expires and within the outcome deadline")
    require(at < timestamp(request["arrival"]) <= latest, "expected arrival is outside the extension")
    state["extensions"].append(request)
    save(path, state)


def choose(state, observation, at):
    plan = state["plan"]
    if at >= timestamp(deadline(state)):
        return "fallback", "investigation deadline reached"
    if plan["yes"] == plan["no"] and plan["yes"] != "wait":
        return "yes", "both possible answers authorize the same step"
    if observation is not None:
        fields(observation, ["source", "observed_at", "answer", "evidence"])
        require(observation["source"] == plan["source"], "observation from an unselected source")
        require(observation["answer"] in ("yes", "no", "unknown") and text(observation["evidence"]),
                "supply an answer and cited evidence")
        observed_at = timestamp(observation["observed_at"])
        require(observed_at <= at, "observation is in the future")
        previous = state["last_observation"]
        if previous is None or observed_at > timestamp(previous["observed_at"]):
            state["last_observation"] = observation
        elif observed_at == timestamp(previous["observed_at"]):
            require(previous == observation, "conflicting observation at the same time")
    current = state["last_observation"]
    if current:
        usable = freshness({"observed_at": current["observed_at"], "max_age_minutes": plan["max_age_minutes"]}, at)
        if usable == "current" and current["answer"] != "unknown" and plan[current["answer"]] != "wait":
            return current["answer"], "fresh observation from the selected source"
    return None, None


def check(path, state, observation, at):
    if state["decision"]:
        return
    require(not state["last_check"] or at >= timestamp(state["last_check"]), "clock predates the last check")
    branch, reason = choose(state, observation, at)
    state["last_check"] = at.isoformat()
    if branch:
        state["decision"] = {"branch": branch, "reason": reason, "at": state["last_check"]}
    # Persist the winning decision before starting its child. After a crash even a
    # different observation or an overdue timer must finish this same decision.
    save(path, state)
