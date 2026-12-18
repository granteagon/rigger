"""Rehearse a Support to Engineering review from invented order event streams."""
from task import require
from workspace import fields, identifier


def investigate(order, *, reconcile=True):
    fields(order, ["item", "complete", "events"])
    events = order["events"]
    require(identifier(order["item"]) and type(order["complete"]) is bool
            and isinstance(events, list) and len(events) <= 100, "invalid order evidence")
    seen, attempts, settlements = {}, {}, set()
    timeline = []
    reliable = order["complete"] and bool(events)
    for event in events:
        fields(event, ["event", "attempt", "state"], ["settlement"])
        require(all(identifier(v) for v in event.values())
                and event["state"] in ("failed", "settled", "pending"), "invalid payment observation")
        state, attempt = event["state"], event["attempt"]
        if event["event"] in seen:
            reliable &= seen[event["event"]] == event
            continue
        seen[event["event"]] = event
        settlement = event.get("settlement")
        reliable &= (state == "settled") == bool(settlement) and state != "pending"
        reliable &= attempts.setdefault(attempt, (state, settlement)) == (state, settlement)
        if settlement:
            settlements.add(settlement)
        timeline.append(event)
    count = len(settlements) if reliable else None
    if not reconcile and count is not None and sum(e["state"] == "settled" for e in events) > 1:
        # The first review only observes notifications. Multiple notices need investigation.
        count = None
        decision, reason = "unresolved", "Multiple settlement notices could describe one payment."
        reply = "We’re checking whether the payment notices refer to the same transaction."
    elif count is None:
        decision, reason = "unresolved", "Request complete, consistent payment evidence."
        reply = "We’re still checking your order. We can’t confirm how many payments went through yet."
    elif count > 1:
        decision, reason = "refund-review", "More than one distinct payment settled for this order."
        reply = "We found more than one completed payment for your order. Our billing team needs to review them."
    elif count == 1:
        decision, reason = "hold", "Only one payment settled. A second attempt alone does not justify a refund."
        reply = "Thanks for flagging this. We found one completed payment for your order. Did you receive a second receipt?"
    else:
        decision, reason = "hold", "No payment settled in these records."
        reply = "We couldn’t find a completed payment for this order. Did you receive a receipt?"
    # Deliberately construct the reviewed handoff. Never forward raw events or the customer draft.
    facts = {"order": order["item"], "attempts": len(attempts), "distinct_settlements": count}
    return {"timeline": timeline, "draft": [reply], "decision": decision, "reason": reason,
            "handoff": {"from": "Support", "to": "Engineering", "reviewed_facts": facts,
                        "question": "Did a retry create a second payment for this order?"},
            "next_owner": "Billing reviewer" if decision == "refund-review" else "Engineering"}


def rehearsal(data):
    cases = data["records"]
    require(len(cases) >= 2, "include a second order")
    results = [investigate(order, reconcile=i > 0) for i, order in enumerate(cases)]
    require([r["decision"] for r in results] == data["expected"], "unexpected settlement decision")
    first, second = results[:2]
    first["held"] = ["refund"]
    baseline = investigate(cases[1], reconcile=False)
    return {"first": first,
            "simulated_approval": "Count distinct settlement IDs per order before recommending a refund review.",
            "later": {**second, "without_check": baseline, "hold_reasons": {"refund": second["reason"]}},
            "other_cases": results[2:], "simulated": True,
            "human_decision": "Review the reply and decide separately whether to issue a refund."}
