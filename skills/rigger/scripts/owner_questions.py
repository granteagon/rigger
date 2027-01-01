"""Owner questions and durable answers for one work item in a standing assignment."""
import authority
import investigation
from task import require, text
import workspace


def validate_reply(payload, question, prior):
    workspace.fields(payload, ["question", "choice", "scope", "note"])
    require(payload["question"] == question, "reply targets a different question")
    require(payload["choice"] in ("proceed", "park") and text(payload["note"]), "supply a choice and reason")
    require(payload["scope"] in ("case", "assignment", "propose-project"), "invalid reply scope")
    if prior and prior["origin"] == "owner":
        require(all(prior[k] == v for k, v in payload.items()), "question already answered differently")


def select(base, folder, agreement, state, identity, command, payload):
    ask = state["plan"][state["decision"]["branch"]]["ask"]
    name = ask["topic"]
    terms = agreement["terms"]
    topic = terms["decision_topics"][name]
    question_id = authority.digest([identity["operation"], authority.digest(agreement), state["decision"], ask])
    packet = dict(id=question_id, work=identity["work"], topic=name, questions=topic["questions"],
                  recommendation=topic["recommendation"], owner=terms["escalate_to"], urgency=terms["urgency"],
                  delivery=topic["delivery"], reply_by=ask["reply_by"], review_at=ask["review_at"])
    with workspace.control_lock(base, required=True):
        revision, spec = workspace.current(base)
        require(workspace.same_layout(base, agreement["layout"], revision, spec), "workspace layout changed")
        history = authority.events(folder)
        prior = next((e for e in reversed(history) if e["kind"] == "resolution" and e["question"] == question_id), None)
        opened = any(e["kind"] == "question" and e["id"] == question_id for e in history)
        reply = command == "reply"
        if reply:
            require(agreement["owner"] == authority.local_owner(), "reply requires the authenticated local owner")
            require(opened or prior, "no outstanding owner question for this item")
            validate_reply(payload, question_id, prior)
        if command not in ("reply", "check"):
            return packet, prior
        if prior and (prior["origin"] == "owner" or prior["choice"] == "proceed"):
            return packet, prior
        if prior and not reply:
            return packet, prior

        view = workspace.knowledge.recall(spec, workspace.knowledge.journal(base)[0], agreement["workflow"])
        decision = authority.question_policy(ask, terms, view, history, investigation.now(), payload if reply else None)
        if prior and prior["origin"] == decision.get("origin") and prior.get("basis") == decision.get("basis"):
            return packet, prior

        # Only a question needing attention enters the host's delivery queue. Keep
        # the packet on a park event as well, so an automatic park is one publication.
        if "choice" not in decision:
            packet.update(decision)
            if not opened:
                authority.append(folder, history, "question", **packet)
            return packet, None
        resolution = dict(question=question_id, topic=name, work=identity["work"], scope="case")
        resolution.update(decision)
        if resolution["choice"] == "park":
            resolution["packet"] = packet
        return packet, authority.append(folder, history, "resolution", **resolution)


def inbox(folder):
    """Fold the local delivery queue. Hosts can deduplicate notifications by question ID."""
    pending = {}
    for event in authority.events(folder):
        if event["kind"] == "question":
            pending[event["id"]] = dict(event, status="held", next_due=event["reply_by"])
        elif event["kind"] == "resolution":
            if event["choice"] == "park":
                packet = event["packet"]
                pending[event["question"]] = dict(packet, status="parked", next_due=packet["review_at"])
            else:
                pending.pop(event["question"], None)
    return {mode: [q for q in pending.values() if q["delivery"] == mode]
            for mode in ("digest", "interrupt")}
