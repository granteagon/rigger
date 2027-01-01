"""Local-owner controls for workspace starts and the sandbox meter."""
import hashlib
import json
import os

from bindings import timestamp
import investigation
from task import directory, publish, read, require, text, validate
import workspace


def local_owner():
    require(hasattr(os, "geteuid"), "the local executor requires an authenticated filesystem owner")
    require(os.getuid() == os.geteuid(), "run controls as the filesystem owner")
    return f"uid:{os.geteuid()}"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def events(scope):
    journal = scope / "assignment-controls"
    if not journal.exists() and not journal.is_symlink():
        return []
    return [read(path) for path in workspace.versions(journal)]


def append(folder, previous, kind, **details):
    journal = directory(folder / "assignment-controls", create=True)
    event = dict(details, kind=kind, actor=local_owner(), at=investigation.now().isoformat())
    publish(journal / f"{len(previous) + 1:08d}.json", event)
    return event


def paused(history):
    return next((e["kind"] == "pause" for e in reversed(history) if e["kind"] in ("pause", "resume")), False)


def grants(agreement, history):
    available = {g["id"]: g for g in agreement["terms"]["grants"]}
    for e in history:
        if e["kind"] == "grant":
            available[e["grant"]["id"]] = e["grant"]
        elif e["kind"] == "revoke":
            available.pop(e["grant"], None)
    return available


def workflow_principal(space, workflow):
    return f"{space}/{workflow}"


def validate_grant(grant, space, workflow, sources):
    common = ["id", "principal", "resource", "operation", "audience", "expires"]
    require(isinstance(grant, dict) and set(common) <= grant.keys(), "missing grant fields")
    require(workspace.identifier(grant["id"]), "invalid grant ID")
    require(grant["principal"] == workflow_principal(space, workflow) and grant["audience"] == "owner"
            and grant["resource"] == workflow, "invalid local principal, resource or audience")
    timestamp(grant["expires"])
    if grant["operation"] == "sandbox-credit":
        import credits
        credits.validate(grant, common, sources)
        return
    from economics import ACTIONS
    if grant["operation"] in ACTIONS:
        workspace.fields(grant, common + ["decision", "revision"])
        require(text(grant["decision"]) and text(grant["revision"]), "bind the exact economic decision and revision")
        return
    if grant["operation"] == "meter-test":
        workspace.fields(grant, common + ["unit", "max_amount"])
        require(workspace.identifier(grant["unit"]) and type(grant["max_amount"]) is int
                and grant["max_amount"] > 0, "invalid meter unit or limit")
        return
    require(grant["operation"] == "start-run", "unsupported local operation")
    workspace.fields(grant, common + ["max_runs"], ["exact"])
    require(type(grant["max_runs"]) is int and grant["max_runs"] > 0, "invalid grant limit")
    if "exact" in grant:
        exact = grant["exact"]
        workspace.fields(exact, ["work", "brief"])
        validate("start", exact["brief"])
        require(text(exact["work"]) and set(exact["brief"]["sources"]) <= set(sources),
                "exact approval needs an item and authorized sources")


def validate_topics(topics):
    require(isinstance(topics, dict), "expected named decision topics")
    for name, topic in topics.items():
        require(workspace.identifier(name), "invalid decision topic")
        workspace.fields(topic, ["questions", "recommendation", "default", "delivery"])
        require(workspace.strings(topic["questions"]) and topic["questions"], "bundle the material questions")
        require(topic["recommendation"] in ("proceed", "park") and topic["default"] in ("proceed", "park", "ask"),
                "choose a recommendation and delegated default")
        require(topic["delivery"] in ("digest", "interrupt"), "choose digest or interrupt")


def agreement_for(base, name, revision, spec, workflow, terms):
    require(workflow in spec["workflows"], "unknown workflow")
    workspace.require_unprotected(spec, workflow)
    workspace.fields(terms, ["outcome", "evidence", "sources", "judgment", "max_runs", "urgency",
                             "escalate_to", "routine", "grants"], ["deadline_example", "decision_topics", "goal"])
    require(all(text(terms[k]) for k in ("outcome", "evidence", "judgment", "urgency", "escalate_to")),
            "describe the outcome, evidence, delegated judgment, urgency and escalation destination")
    require(type(terms["max_runs"]) is int and terms["max_runs"] > 0, "invalid assignment budget")
    sources = terms["sources"]
    require(workspace.strings(sources) and sources and set(sources) <= spec["workflows"][workflow].get("uses", {}).keys(),
            "select source IDs bound to the workflow")
    if "goal" in terms:
        from incidents import validate_goal
        validate_goal(terms["goal"], sources)
    if "decision_topics" in terms:
        validate_topics(terms["decision_topics"])
    if "deadline_example" in terms:
        investigation.validate_plan(terms["deadline_example"], sources, terms.get("decision_topics", {}))
    workspace.fields(terms["routine"], ["work", "brief"])
    require(text(terms["routine"]["work"]), "missing routine item")
    validate("start", terms["routine"]["brief"])
    require(isinstance(terms["grants"], list), "expected a list of grants")
    for grant in terms["grants"]:
        validate_grant(grant, base.name, workflow, sources)
    require(len({g["id"] for g in terms["grants"]}) == len(terms["grants"]), "duplicate grant ID")
    return {"version": 1, "workspace": base.name, "assignment": name, "owner": local_owner(),
            "workflow": workflow, "layout": revision, "terms": terms}


def evaluate(agreement, history, space_paused, work, brief, operation, *, at):
    """Evaluate one proposed local effect without reserving or writing anything."""
    if operation != "start-run":
        return {"status": "manual", "reason": "executor cannot enforce this operation"}
    if space_paused or paused(history):
        return {"status": "held", "reason": "workspace paused" if space_paused else "assignment paused"}
    if "terms" not in agreement:
        return {"status": "allowed"}
    terms = agreement["terms"]
    if agreement["owner"] != local_owner() or not set(brief["sources"]) <= set(terms["sources"]):
        return {"status": "manual", "reason": "principal or sources outside the agreement"}
    reservations = [e for e in history if e["kind"] == "reserve"]
    prior = next((e for e in reservations if e["work"] == work), None)
    if prior:
        require(prior["brief_digest"] == digest(brief), "work identity already has different inputs")
    elif len(reservations) >= terms["max_runs"]:
        return {"status": "held", "reason": "assignment run budget exhausted"}
    for grant in grants(agreement, history).values():
        if prior and grant["id"] != prior["grant"]:
            continue
        if (grant["principal"] != workflow_principal(agreement["workspace"], agreement["workflow"])
                or grant["resource"] != agreement["workflow"] or grant["operation"] != operation
                or grant["audience"] != "owner" or at >= timestamp(grant["expires"])):
            continue
        if "exact" in grant and grant["exact"] != {"work": work, "brief": brief}:
            continue
        used = sum(e["grant"] == grant["id"] for e in reservations)
        if prior or used < grant["max_runs"]:
            return {"status": "allowed", "grant": grant["id"], "reserved": bool(prior)}
    return {"status": "manual", "reason": "no current grant covers this action",
            "escalate_to": terms["escalate_to"]}


def question_policy(ask, terms, view, history, at, reply=None):
    """Select a predeclared response using the same policy for rehearsal and execution."""
    name = ask["topic"]
    topic = terms["decision_topics"][name]
    matches = [row for row in view["decisions"] if row["subject"] == name]
    due = at >= timestamp(ask["reply_by"])
    if name in view["conflicts"]:
        if due:
            return {"choice": "park", "origin": "conflict", "note": "Owner must reconcile conflicting decisions"}
        return {"conflict": True}
    basis = {row["id"]: row["revision"] for row in matches}
    if matches and matches[0]["value"] in ("proceed", "park"):
        result = dict(choice=matches[0]["value"], origin="approved decision", note="Applicable approved workflow decision")
    elif due and not (reply and ask["on_timeout"] == "park"):
        result = dict(choice=ask["on_timeout"], origin="timeout", note="Owner's reply deadline reached")
    elif reply:
        result = dict(reply, origin="owner")
    elif matches:
        return {"prior_decisions": list(basis)}
    else:
        default = next((e for e in reversed(history) if e["kind"] == "resolution" and e["topic"] == name
                        and e["origin"] == "owner" and e["scope"] == "assignment"), None)
        if default:
            result = dict(choice=default["choice"], origin="assignment default", note=default["note"],
                          source_question=default["question"])
        elif topic["default"] != "ask":
            result = dict(choice=topic["default"], origin="delegated default", note=terms["judgment"])
        else:
            return {}
    return dict(result, basis=basis)


def preview(base, agreement, spec):
    terms = agreement["terms"]
    routine = terms["routine"]
    is_paused = paused(events(base))
    history = []
    root = base / "assignments"
    if root.exists():
        folder = directory(root) / agreement["assignment"]
        if folder.exists() and (directory(folder) / "agreement.json").exists():
            require(read(folder / "agreement.json") == agreement, "assignment already has a different agreement")
            history = events(folder)
    known = workspace.knowledge.recall(spec, workspace.knowledge.journal(base)[0], agreement["workflow"])

    def example(operation, brief, at):
        verdict = evaluate(agreement, history, is_paused, routine["work"], brief, operation, at=at)
        if verdict["status"] == "allowed" and known["conflicts"]:
            return {"status": "held", "reason": "conflicting project decisions"}
        if verdict["status"] == "allowed" and "goal" in terms:
            return dict(verdict, status="conditional", signal_source=terms["goal"]["signal_source"],
                        reason="a new investigation requires current incident evidence")
        return verdict

    at = investigation.now()
    missed = {"status": "manual", "reason": "deadline without a delegated fallback",
              "urgency": terms["urgency"], "escalate_to": terms["escalate_to"]}
    if "deadline_example" in terms:
        plan = terms["deadline_example"]
        fallback = plan["fallback"]
        due = max(at, timestamp(plan["investigation_deadline"]))
        if "ask" in fallback:
            ask = fallback["ask"]
            resolution = question_policy(ask, terms, known, history, due)
            if resolution.get("choice") == "proceed":
                missed = example("start-run", ask["brief"], due)
            else:
                missed = {"status": "parked" if resolution.get("choice") == "park" else "manual",
                          "escalate_to": terms["escalate_to"]}
            missed.update(topic=ask["topic"], response=resolution)
        elif "defer" in fallback:
            missed = {"status": "deferred", "reason": fallback["defer"]}
        else:
            missed = example("start-run", fallback, due)
        missed = dict(missed, fallback=fallback, as_of=due.isoformat())
    operations = ["start-run"]
    for operation in ("meter-test", "sandbox-credit"):
        if any(g["operation"] == operation for g in grants(agreement, history).values()):
            operations.append(operation)
    return {"agreement": agreement, "project_checks": spec["workflows"][agreement["workflow"]].get("uses", {}),
            "digest": digest(agreement), "executor": "local workspace",
            "enforced_operations": operations, "routine": example("start-run", routine["brief"], at),
            "external_commitment": example("external-commitment", None, at), "missed_deadline": missed}


def authorize(base, folder, agreement, decision, brief, reserve=False):
    revision, spec = workspace.current(base)
    workspace.require_unprotected(spec, agreement["workflow"])
    require(workspace.same_layout(base, agreement["layout"], revision, spec), "workspace layout changed")
    history = events(folder)
    verdict = evaluate(agreement, history, paused(events(base)), decision["work"], brief, "start-run",
                       at=investigation.now())
    goal = agreement.get("terms", {}).get("goal")
    if goal and verdict["status"] == "allowed":
        from incidents import admission
        reason = admission(folder, goal, history, decision)
        if reason:
            return {"status": "held", "reason": reason}, spec
    if reserve and verdict.get("grant") and not verdict["reserved"]:
        append(folder, history, "reserve", grant=verdict["grant"], work=decision["work"], brief_digest=digest(brief),
               **({"operation": decision["operation"]} if goal else {}))
    return verdict, spec


def change(scope, command, agreement=None, payload=None):
    previous = events(scope)
    if command in ("pause", "resume"):
        if paused(previous) != (command == "pause"):
            append(scope, previous, command)
        return {"paused": command == "pause"}
    require("terms" in agreement and agreement["owner"] == local_owner(), "a local owner agreement is required")
    available = grants(agreement, previous)
    if command == "grant":
        validate_grant(payload, agreement["workspace"], agreement["workflow"], agreement["terms"]["sources"])
        if available.get(payload["id"]) == payload:
            return {"grant": payload["id"]}
        require(payload["id"] not in available and all(e.get("grant") != payload["id"] for e in previous
                if e["kind"] == "revoke"), "choose a fresh grant ID")
        append(scope, previous, command, grant=payload)
        return {"grant": payload["id"]}
    if payload not in available:
        require(any(e["kind"] == "revoke" and e["grant"] == payload for e in previous), "unknown grant")
    else:
        append(scope, previous, "revoke", grant=payload)
    return {"revoked": payload}
