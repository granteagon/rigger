"""Opt-in local routing. Run with python3 -I -B. No workspace discovery."""
import argparse
from contextlib import contextmanager, nullcontext
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from task import ID, NEXT, directory, history, publish, read, require, text, unique, validate
from bindings import assess
from core_update import exclusive
import knowledge
import preconditions as gates

SPACE = "w-" + ID


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value)


def provider_id(value):
    # Preserve older simple references. A colon alone does not make a URI a skill.
    if identifier(value):
        return True
    from blueprint import valid_provider
    return valid_provider(value)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys() <= set(required) | set(optional),
            "missing or unexpected fields")


def mapping(obj):
    require(isinstance(obj, dict) and all(map(identifier, obj)), "expected a map of stable IDs")
    return obj


def strings(items):
    return isinstance(items, list) and all(map(text, items)) and len(items) == len(set(items))


def bindings(spec, flow):
    return {role: flow.get("bindings", {}).get(role, spec["specialists"][role])
            for role in flow.get("specialists", [])}


def layout(spec):
    fields(spec, ["name", "factories", "workflows"], ["resources", "specialists", "blueprints"])
    require(text(spec["name"]) and spec["workflows"], "missing workspace or workflow")
    for owner in mapping(spec["factories"]).values():
        fields(owner, ["owner"], ["discipline"])
        require("discipline" not in owner or identifier(owner["discipline"]), "invalid discipline")
        require(text(owner["owner"]), "missing owner")
    specialists = mapping(spec.get("specialists", {}))
    require(all(map(text, specialists.values())), "missing specialist reference")
    resources = mapping(spec.get("resources", {}))
    for item in resources.values():
        if isinstance(item, dict) and "checkout" in item:
            fields(item, ["checkout"])
            require(text(item["checkout"]) and Path(item["checkout"]).is_absolute(),
                    "use an absolute checkout root")
        else:
            fields(item, ["reference", "revision"])
            require(all(map(text, item.values())), "missing reference or revision")
    for flow in mapping(spec["workflows"]).values():
        fields(flow, ["factory", "purpose"], ["uses", "specialists", "handoffs", "bindings",
                                                 "voice", "checks", "preconditions", "review_blueprint"])
        roles = flow.get("specialists", [])
        require(strings(roles) and set(roles) <= specialists.keys(), "unknown specialist")
        local = mapping(flow.get("bindings", {}))
        require(local.keys() <= set(roles) and all(map(provider_id, local.values())), "invalid local binding")
        require("voice" not in flow or text(flow["voice"]), "empty voice override")
        checks = flow.get("checks", [])
        require(strings(checks) and all(map(identifier, checks)), "use distinct check IDs")
        if "review_blueprint" in flow:
            guide = flow["review_blueprint"]
            fields(guide, ["id", "version", "verification", "required", "check", "rule", "metric", "limit"])
            require(guide["rule"] in ("at-most", "at-least") and type(guide["limit"]) is int
                    and text(guide["metric"]), "invalid review rule")
            require(identifier(guide["id"]) and text(guide["version"]) and identifier(guide["check"])
                    and strings(guide["verification"]) and guide["verification"]
                    and strings(guide["required"]) and set(guide["required"]) <= set(roles),
                    "invalid review Blueprint or missing capability")
        if "preconditions" in flow:
            rules = mapping(flow["preconditions"])
            blueprint_check = flow.get("review_blueprint", {}).get("check")
            names = set(checks).union(rules)
            if blueprint_check:
                names.add(blueprint_check)
            require(rules and blueprint_check not in rules and len(names) <= 100,
                    "use distinct blocking check IDs within the review limit")
            for rule in rules.values():
                fields(rule, ["reviewers", "max_age_seconds", "decision"], ["steps", "except_scopes"])
                reviewers = mapping(rule["reviewers"])
                require(reviewers and reviewers.keys() <= set(roles) and all(map(identifier, reviewers.values())),
                        "attach each reviewer and specify its evidence source ID")
                require(type(rule["max_age_seconds"]) is int and rule["max_age_seconds"] > 0
                        and text(rule["decision"]), "specify freshness and one owner decision")
                steps = rule.get("steps", list(gates.STEPS))
                exempt = rule.get("except_scopes", [])
                require(strings(steps) and steps and set(steps) <= set(gates.STEPS)
                        and ("queue" in steps) == ("execute" in steps), "invalid protected steps")
                require(strings(exempt) and all(map(identifier, exempt)), "invalid exempt scopes")
        for target, output in mapping(flow.get("handoffs", {})).items():
            require(target in spec["workflows"] and text(output), "invalid handoff")
        require(identifier(flow["factory"]) and flow["factory"] in spec["factories"]
                and text(flow["purpose"]), "unknown factory or missing purpose")
        for key, binding in mapping(flow.get("uses", {})).items():
            fields(binding, ["access", "checks"])
            require(key in resources and binding["access"] in ("read", "propose", "edit")
                    and strings(binding["checks"]) and binding["checks"], "invalid resource binding")
    # Groups never nest. Only directed workflow handoffs can form a cycle.
    pending = {name: set(flow.get("handoffs", {})) for name, flow in spec["workflows"].items()}
    while pending:
        leaves = {name for name, edges in pending.items() if not edges}
        require(leaves, "cyclic handoff")
        pending = {name: edges - leaves for name, edges in pending.items() if name not in leaves}
    return spec


@contextmanager
def control_lock(base, required=False):
    # Controls and header creation share this lock. A process death releases it.
    try:
        import fcntl
    except ImportError:
        require(not required, "assignment controls require local filesystem locking")
        yield
        return
    fd = os.open(base, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def space_path(space, create=False):
    require(re.fullmatch(SPACE, space), "invalid workspace ID")
    home = Path.home()
    require(home.is_absolute(), "expected an absolute home")
    root = directory(directory(home / ".rigger", create) / "workspaces", create)
    base = root / space
    if create:
        base.mkdir(mode=0o700)
        for name in ("layouts", "runs"):
            directory(base / name, True)
    return directory(base)


def versions(folder):
    files = sorted(directory(folder).glob("*.json"))
    require(all(p.name == f"{i:08d}.json" for i, p in enumerate(files, 1)), "missing revision")
    return files


def current(base):
    files = versions(base / "layouts")
    require(files, "missing workspace configuration")
    return len(files), layout(read(files[-1]))


def check_new_routes(base, previous, spec):
    # Undo can retire a new route. Reusing its ID would reconnect pinned history.
    added = spec["workflows"].keys() - previous["workflows"].keys()
    if added and (base / "adoptions").exists():
        for prior in versions(base / "layouts")[:-1]:
            require(added.isdisjoint(read(prior)["workflows"]), "choose a fresh ID for a retired workflow")


def configure(args, spec, importing=False):
    layout(spec)
    if args.command == "create":
        require(importing or "blueprints" not in spec, "use the Blueprint preview for imports")
        space = "w-" + secrets.token_hex(8)
        base = space_path(space, True)
        revision = 1
    else:
        space = args.space
        base = space_path(space)
        number, previous = current(base)
        require(args.revision == number, "stale configuration")
        require(importing or spec.get("blueprints") == previous.get("blueprints"),
                "preserve Blueprint history, use the Blueprint preview for upgrades")
        for name, flow in previous["workflows"].items():
            require(name in spec["workflows"] and spec["workflows"][name]["factory"] == flow["factory"],
                    "keep existing workflow identities and factory assignments")
        check_new_routes(base, previous, spec)
        revision = number + 1
    with exclusive(base, wait=True):
        publish(base / "layouts" / f"{revision:08d}.json", spec)
    return {"workspace": space, "revision": revision}


def select(spec, args):
    flows = spec["workflows"]
    if args.workflow:
        require(args.workflow in flows, "unknown workflow")
        candidates = [args.workflow]
    else:
        candidates = list(flows)
    if args.factory:
        candidates = [k for k in candidates if flows[k]["factory"] == args.factory]
    if args.resource and not (args.workflow or args.factory):
        candidates = [k for k in candidates if args.resource in flows[k].get("uses", {})]
    require(candidates, "no matching workflow in this workspace")
    return sorted(candidates)


def git(root, *args):
    # Ambient worktree overrides must never redirect a declared resource.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.check_output(["git", "-C", str(root), "rev-parse", *args],
                                   stderr=subprocess.DEVNULL, env=env, text=True).rstrip("\n")


def checkout(location):
    root = Path(location)
    require(root.is_absolute() and root.resolve() == root and (root / ".git").exists(),
            "expected a canonical Git checkout root")
    require(Path(git(root, "--show-toplevel")).resolve() == root, "wrong checkout")
    return root


def snapshot(spec, name):
    flow = spec["workflows"][name]
    factory = flow["factory"]
    resources = {}
    for key, binding in flow.get("uses", {}).items():
        item = dict(spec["resources"][key], **binding)
        if "checkout" in item:
            root = checkout(item["checkout"])
            item["revision"] = git(root, "--verify", "HEAD^{commit}")
        resources[key] = item
    starter = spec.get("blueprints", {}).get(factory)
    guide = {key: flow[key] for key in ("voice", "checks", "preconditions", "review_blueprint") if key in flow}
    if starter and starter["manifest"]["workflow"]["id"] == name:
        require(set(starter["manifest"]["required"]) <= set(flow.get("specialists", [])),
                "required Blueprint capability missing from this workflow")
        guide["blueprint"] = {k: starter["manifest"][k] for k in
                              ("id", "version", "required", "optional", "sources", "learning", "verification")}
        if "activities" in starter["manifest"]:
            guide["blueprint"]["activities"] = starter["manifest"]["activities"]
    return {"factory": factory, **spec["factories"][factory], **guide,
            "specialists": bindings(spec, flow),
            "handoffs": flow.get("handoffs", {}),
            "workflow": name, "purpose": flow["purpose"], "resources": resources}


def adoption(factory):
    if factory:
        require(re.fullmatch(ID, factory), "invalid ordinary factory ID")
        base = directory(directory(directory(Path.home() / ".rigger") / "tasks") / factory)
        info = read(base / "factory.json")
        require(info.get("id") == factory and info.get("format") == 1, "unknown task factory")
        return {"existing": factory, "workflow": info["workflow"], "history": "keep in place"}
    root = checkout(Path(git(Path.cwd(), "--show-toplevel")).resolve())
    state = Path(git(root, "--path-format=absolute", "--git-common-dir")) / "rigger"
    pointer = state / "factory.json"
    require(not state.is_symlink() and not pointer.is_symlink() and pointer.is_file(),
            "missing or linked factory pointer")
    info = json.loads(pointer.read_bytes())
    require(isinstance(info, dict) and info.get("mode") in ("team", "private")
            and info.get("contract_version", 1) in (1, 2), "unsupported factory pointer")
    return {"existing": str(root), "mode": info["mode"], "history": "keep in place",
            "resource": {"checkout": str(root)}, "revision": git(root, "--verify", "HEAD^{commit}")}


def structure(args):
    if not args.space:
        require(not (args.task and args.checkout), "choose one factory")
        if args.task or args.checkout:
            return adoption(args.task)
        return {"mode": "single", "path": ["factory", "workflow", "run"],
                "optional": ["workspace", "discipline"]}
    require(not (args.task or args.checkout), "choose one workspace")
    revision, spec = current(space_path(args.space))
    return {"workspace": args.space, "revision": revision, "definition": spec}


def same_layout(base, original, revision, spec):
    # An exact restoration can resume a handoff. Keep rejecting redirected routes.
    return original == revision or read(directory(base / "layouts") / f"{original:08d}.json") == spec


def handoff_token(key, target):
    return hashlib.sha256((key + "/" + target).encode()).hexdigest()[:16]


def handoff(key, target, brief):
    folder = run_folder(key)
    require("incident" not in read(folder / "00000000.json"), "use the incident offer and receiver acceptance")
    records, allowed = history(folder, key)
    require(not allowed or allowed == ["learning"], "review the source draft before handoff")
    if records[0].get("criteria") or gates.applicable(records[0]["selection"], records[0].get("subject", {})):
        review = next(row for row in reversed(records) if row["step"] == "reviewed")
        require(review.get("trace", {}).get("outcome") == "ready",
                "resolve held project checks before handoff")
    selected = records[0]["selection"]
    require(target in selected["handoffs"], "handoff not declared")
    base = folder.parent.parent
    revision, spec = current(base)
    require(same_layout(base, records[0]["layout"], revision, spec),
            "layout changed, reconcile before handoff")
    check_knowledge(base, spec, records[0])
    # One receiver per declared edge. A retry cannot launch another copy.
    token = handoff_token(key, target)
    receipt = {"from": selected["workflow"], "deliverable": selected["handoffs"][target]}
    child = begin(base, records[0]["layout"], spec, target, brief, token, receipt, records[0])
    return {"run": child["run"], "target": target}


def prepare(base, revision, spec, name, brief):
    require(isinstance(brief, dict), "expected a task brief")
    brief = dict(brief)
    subject = brief.pop("subject", None)
    if subject is not None:
        fields(subject, ["item", "promise", "scope", "revision", "intent", "request"])
        require(identifier(subject["item"]) and identifier(subject["scope"]) and all(map(text, subject.values()))
                and subject["intent"] in ("discover", "produce"), "invalid production subject")

    criteria = {}
    if "criteria" in brief:
        criteria = mapping(brief.pop("criteria"))
        require(criteria, "supply at least one project criterion")
    validate("start", brief)
    view = knowledge.recall(spec, knowledge.journal(base)[0], name)
    require(not view["conflicts"], "conflicting decisions, use recall before starting")
    selected = snapshot(spec, name)
    first = {"step": "start", "content": brief, "layout": revision, "selection": selected,
             "decisions": knowledge.dependencies(view)}
    if subject:
        first["subject"] = subject
    if criteria:
        checks = set(selected.get("checks", [])) | set(selected.get("preconditions", {}))
        if "review_blueprint" in selected:
            checks.add(selected["review_blueprint"]["check"])
        for decision, criterion in criteria.items():
            fields(criterion, ["revision", "checks"])
            number, names = criterion["revision"], criterion["checks"]
            require(type(number) is int and first["decisions"].get(decision) == number,
                    "use a current decision for this reader")
            require(strings(names) and names and all(map(identifier, names)),
                    "name each deliverable check once")
            require(checks.isdisjoint(names), "use a separate check ID for each obligation")
            checks.update(names)
        require(len(checks) <= 100, "split work into smaller reviews")
        first["criteria"] = criteria
    return first, view


def require_unprotected(spec, name):
    require(not protected(spec, name), "protected workflows require a manual guarded start")


def prepare_start(base, revision, spec, name, brief, token=None):
    """Assignments and incident transfers cannot supply a guarded dependency chain."""
    require_unprotected(spec, name)
    first, view = prepare(base, revision, spec, name, brief)
    first["run"] = base.name + "/" + (token or secrets.token_hex(8))
    return first, view


def begin(base, revision, spec, name, brief, token=None, receipt=None, parent=None):
    first, view = prepare(base, revision, spec, name, brief)
    key = base.name + "/" + (token or secrets.token_hex(8))
    folder = directory(base / "runs") / key.split("/")[1]
    first["run"] = key
    if receipt:
        first["handoff"] = receipt
        if protected(spec, parent["selection"]["workflow"]) or parent.get("upstream"):
            first["upstream"] = parent["run"]
        if parent.get("subject"):
            require(first.get("subject") == parent["subject"], "preserve the approved subject across handoffs")
    # Resolve inputs and Git resources before serializing the final local checks.
    with exclusive(base, wait=True):
        require(current(base)[1] == spec, "layout changed, recheck the selected reader")
        if parent:
            check_knowledge(base, spec, parent)
            sender, _ = history(run_folder(parent["run"]), parent["run"])
            enforce(base, spec, sender, "handoff")
            if first["selection"].get("preconditions"):
                enforce(base, spec, [first], "handoff")
        check_knowledge(base, spec, first)
        try:
            folder.mkdir(mode=0o700)
        except FileExistsError:
            prior = read(directory(folder) / "00000000.json")
            require(receipt and first == prior, "handoff already started with different inputs")
        else:
            publish(folder / "00000000.json", first)
    return dict(report(key, *history(folder, key), base), knowledge=view)


def report(key, records, allowed, base, *, resume=False):
    start = records[0]
    result = {"run": key, "layout": start["layout"], "selection": start["selection"],
              "index": len(records), "next": allowed}
    if resume or (allowed and allowed[0] in ("draft", "revise")):
        spec = current(base)[1]
        if resume:
            header = {k: v for k, v in start.items() if k != "upstream"}
            result.update(check_knowledge(base, spec, start, False), history=[header, *records[1:]])
        decision = disposition(base, spec, records, "resume" if resume else allowed[0])
        if decision:
            result["preflight"] = decision
            if decision["outcome"] != "READY":
                result["next"] = [step for step in allowed if step in ("evidence", "learning", "reviewed")]
    if len(records) > 1 and isinstance(records[1]["content"], dict):
        result["assessment"] = assess(records[1]["content"], start["content"]["sources"])
    return result


def run_folder(key):
    require(re.fullmatch(SPACE + "/" + ID, key), "invalid workspace run")
    space, run = key.split("/")
    return directory(directory(space_path(space) / "runs") / run)


def check_knowledge(base, spec, start, writing=True):
    name = start["selection"]["workflow"]
    pinned = start["selection"]
    if name not in spec["workflows"]:
        require(not writing, "retired workflow, start a new run")
        return {"context_changed": True, "knowledge": {"decisions": [], "conflicts": []},
                "recheck": sorted(start.get("decisions", {}))}
    owner = spec["factories"][spec["workflows"][name]["factory"]]
    changed = (pinned["factory"] != spec["workflows"][name]["factory"]
               or pinned["owner"] != owner["owner"]
               or pinned.get("discipline") != owner.get("discipline")
               or pinned["purpose"] != spec["workflows"][name]["purpose"])
    if changed:
        require(not writing, "reader context changed, start a new run")
        return {"context_changed": True, "knowledge": {"decisions": [], "conflicts": []},
                "recheck": sorted(start.get("decisions", {}))}
    view = knowledge.recall(spec, knowledge.journal(base)[0], name)
    recheck = knowledge.changes(start, view)
    if writing:
        require(not recheck and not view["conflicts"], "knowledge changed, resume and recheck")
    return {"knowledge": view, "recheck": recheck}


def validate_trace(trace, start):
    """Record assertions from the reviewer, never infer use from the layout."""
    fields(trace, ["skills", "decisions", "outcome", "holds"], ["observations", "job"])
    require(strings(trace["skills"]) and set(trace["skills"]) <= start["selection"]["specialists"].keys(),
            "cite only assigned roles")
    for key, revision in mapping(trace["decisions"]).items():
        require(type(revision) is int and start.get("decisions", {}).get(key) == revision,
                "cite a pinned decision revision")
    require(strings(trace["holds"]) and all(map(identifier, trace["holds"]))
            and trace["outcome"] in ("ready", "held", "unknown"), "invalid review disposition")
    require((trace["outcome"] == "held") == bool(trace["holds"]), "supply hold reasons for held work")
    require("job" not in trace or identifier(trace["job"]), "invalid job ID")
    observations = trace.get("observations", [])
    require(isinstance(observations, list) and len(observations) <= 100, "invalid observations")
    seen = set()
    for row in observations:
        fields(row, ["check", "result"], ["role"])
        check, result = row["check"], row["result"]
        require(identifier(check) and check not in seen and result in
                ("pass", "fail", "stale", "missing-input", "missing-skill", "conflict", "deliberate"),
                "use one observed result per named check")
        if "role" in row:
            require(identifier(row["role"]) and (result == "missing-skill" or row["role"] in trace["skills"]),
                    "attribute checks only to used roles")
        seen.add(check)
    selection = start["selection"]
    blocking = gates.applicable(selection, start.get("subject", {}))
    required = set(selection.get("checks", [])) | blocking.keys()
    if "review_blueprint" in selection:
        required.add(selection["review_blueprint"]["check"])
    require(required <= seen, "missing workflow check result")
    results = {o["check"]: o["result"] for o in observations}
    for name in blocking:
        require(results[name] == "pass" or (trace["outcome"] == "held" and name in trace["holds"]),
                "hold each failed blocking check by ID")
    for decision, criterion in start.get("criteria", {}).items():
        require(trace["decisions"].get(decision) == criterion["revision"],
                "cite the applicable project decision")
        for name in criterion["checks"]:
            require(name in results, "missing deliverable check")
            require(results[name] == "pass" or
                    (trace["outcome"] == "held" and name in trace["holds"]),
                    "hold each unverified deliverable by check ID")
    return trace


def protected(spec, name):
    """A receiver may have a dependency even when its own workflow has no rules."""
    pending = [key for key, flow in spec["workflows"].items() if flow.get("preconditions")]
    seen = set()
    while pending:
        key = pending.pop()
        if key == name:
            return True
        if key not in seen:
            seen.add(key)
            pending.extend(spec["workflows"][key].get("handoffs", {}))
    return False


def disposition(base, spec, records, step, reviews=None):
    """Re-read the entire dependency chain without forwarding another owner's evidence."""
    first = records[0]
    selected = first["selection"]
    name = selected["workflow"]
    flow = spec["workflows"].get(name, {})
    if "upstream" in first:
        parent = first["upstream"]
        require(parent.split("/")[0] == base.name and handoff_token(parent, name) == first["run"].split("/")[1],
                "invalid upstream dependency")
        sender, _ = history(run_folder(parent), parent)
        upstream = disposition(base, spec, sender, "handoff")
        if upstream and upstream["outcome"] != "READY":
            return gates.hold("upstream", "Sending workflow requires a fresh review")
    elif first.get("handoff") and protected(spec, first["handoff"]["from"]):
        return gates.hold("upstream", "Start a new handoff with a verified dependency")
    if not selected.get("preconditions") and not flow.get("preconditions"):
        if first.get("subject", {}).get("intent") == "discover":
            return gates.hold("intent", "Discovery only", "Request production for this exact scope?")
        return None
    check = next(iter(selected.get("preconditions") or flow["preconditions"]))
    if not first.get("subject"):
        return gates.hold(check, "Start a scoped run with an explicit subject")
    try:
        check_knowledge(base, spec, first)
        require(snapshot(spec, name) == selected, "Workflow, reviewer or resource revision changed")
        for row in records:
            if row["step"] == "reviewed" and gates.applicable(selected, first["subject"]):
                trace = validate_trace(row.get("trace"), first)
                require(trace["outcome"] == "ready", "Resolve the held review in a new run")
        return gates.evaluate(base, records, step, reviews)
    except (OSError, subprocess.CalledProcessError, ValueError, OverflowError) as exc:
        return gates.hold(check, str(exc) if isinstance(exc, ValueError) else "Inputs unavailable")


def enforce(base, spec, records, step):
    result = disposition(base, spec, records, step)
    if result:
        gates.record(base, records[0], step, result)
        require(result["outcome"] == "READY", json.dumps(result))


def guard(key, step, request, *, workflow=None, preview=False, reviews=None):
    """Direct requests supply the full brief. Run calls supply the current subject."""
    require(step in gates.STEPS or step == "premise", "unknown production step")
    space, sep, _ = key.partition("/")
    require(reviews is None or not sep, "live project returns require a direct request")
    base = space_path(space)
    with exclusive(base, wait=True):
        revision, spec = current(base)
        if sep:
            records, _ = history(run_folder(key), key)
            first = records[0]
            require(workflow is None or workflow == first["selection"]["workflow"], "wrong workflow")
        else:
            require(identifier(workflow) and workflow in spec["workflows"], "select an explicit workflow")
            try:
                first, _ = prepare(base, revision, spec, workflow, request)
            except (ValueError, OSError, subprocess.CalledProcessError) as exc:
                rules = spec["workflows"][workflow].get("preconditions")
                if not rules or step == "premise":
                    raise
                reason = str(exc) if isinstance(exc, ValueError) else "Inputs unavailable"
                result = gates.hold(next(iter(rules)), reason)
                if not preview:
                    gates.record(base, {"selection": {"workflow": workflow}}, step, result)
                return result
            records = [first]
        subject = first.get("subject", {})
        if step == "premise":
            require(subject, "specify the item and requested scope")
            pin = gates.binding(space, records)
            return {"bindings": {name: knowledge.digest([pin, name])
                                 for name in gates.applicable(first["selection"], subject)}}
        if sep and request != first.get("subject"):
            result = gates.hold("subject", "Changed request or inputs. Start a new review.")
        else:
            result = disposition(base, spec, records, step, reviews)
        if reviews is not None and (not result or (result["outcome"] == "READY" and not result["evidence"])):
            result = gates.hold("policy", "Expected a protected step for live project returns")
        if not result:
            return {"outcome": "READY", "evidence": []}
        if not preview:
            gates.record(base, first, step, result)
        return result


def perform(key, step, request, action, *, workflow=None):
    """Host adapter. Call once per side effect, including inside the queued worker."""
    decision = guard(key, step, request, workflow=workflow)
    if decision.get("outcome") == "READY":
        action()
    return decision


def advance(args):
    folder = run_folder(args.run)
    header = read(folder / "00000000.json")
    raw = sys.stdin.read() if args.command in ("save", "bind") else None
    if "incident" in header or args.reader is not None:
        from incidents import access
        base = folder.parent.parent
        with control_lock(base, required=True):
            revision, spec = current(base)
            if args.command == "resume" and args.reader != header["selection"]["workflow"]:
                return {"status": "restricted"}
            access(base, header, args.reader, spec, revision)
            return checkpoint(args, folder, raw, locked=True)
    return checkpoint(args, folder, raw)


def checkpoint(args, folder, raw, locked=False):
    records, allowed = history(folder, args.run)
    if args.command == "verify":
        result = {}
        for name, item in records[0]["selection"]["resources"].items():
            if "checkout" not in item:
                result[name] = "check reference with its reader"
                continue
            try:
                head = git(checkout(item["checkout"]), "--verify", "HEAD^{commit}")
                result[name] = "unchanged" if head == item["revision"] else "changed"
            except (ValueError, OSError, subprocess.CalledProcessError):
                result[name] = "unavailable"
        return {"run": args.run, "resources": result}
    base = folder.parent.parent
    if args.command == "resume":
        return report(args.run, records, allowed, base, resume=True)
    require(args.index == len(records) and args.step in allowed, "stale or invalid step, resume first")
    require(not getattr(args, "deliver_to", None) or args.step == "reviewed", "select a recipient during review")
    sources = records[0]["content"]["sources"]
    resources = records[0]["selection"]["resources"]
    record = {"run": args.run, "step": args.step}
    trace = getattr(args, "trace", False)
    require(not trace or args.step == "reviewed", "record usage at review only")
    selection = records[0]["selection"]
    if args.step == "reviewed" and (selection.get("checks") or selection.get("review_blueprint")
                                    or records[0].get("criteria")
                                    or gates.applicable(selection, records[0].get("subject", {}))):
        require(trace, "record workflow checks with reviewed --trace")
    with_outcome = getattr(args, "outcome", False)
    require(not with_outcome or (args.step == "learning" and args.reader), "select a reader and the learning checkpoint")
    if args.step == "learning":
        from datetime import datetime, timezone
        import outcome_review
        at = datetime.now(timezone.utc)
        if with_outcome:
            packet = json.loads(raw, object_pairs_hook=unique)
            fields(packet, ["summary", "outcome"])
            content = packet["summary"]
            outcome = outcome_review.close_report(packet["outcome"], records, at)
            if outcome.get("resolves"):
                outcome_review.check_resolutions(base, args.reader, outcome)
        else:
            content = raw.strip()
            outcome = outcome_review.unknown(records[0])
        record.update(closed_at=at.isoformat(), outcome=outcome)
    elif args.command == "bind":
        content = json.loads(raw, object_pairs_hook=unique)
        require(isinstance(content, dict), "expected structured evidence")
    elif args.step == "reviewed" and (resources or trace or getattr(args, "deliver_to", None)):
        review = json.loads(raw, object_pairs_hook=unique)
        target = args.deliver_to
        fields(review, ["summary", "checks"] + (["trace"] if trace else []) + (["deliverable"] if target else []))
        if target:
            require("incident" in records[0] and target in records[0]["selection"]["handoffs"], "undeclared incident handoff")
            validate("start", review["deliverable"])
            record["delivery"] = {"target": target, "brief": review["deliverable"]}
        if trace:
            record["trace"] = validate_trace(review["trace"], records[0])
        checks = review["checks"]
        fields(checks, resources)
        for resource, item in resources.items():
            fields(checks[resource], item["checks"])
            require(all(map(text, checks[resource].values())), "missing check receipt")
        record["checks"] = checks
        content = review["summary"]
    else:
        require(args.step != "evidence" or len(sources) == 1, "use bind for multi-source evidence")
        content = raw.strip()
    validate(args.step, content, sources)
    with nullcontext() if locked else exclusive(base, wait=True):
        spec = current(base)[1]
        if args.step in ("draft", "revise") or (args.step == "reviewed" and
                record.get("trace", {}).get("outcome", "ready") == "ready"):
            enforce(base, spec, records, args.step)
        check_knowledge(base, spec, records[0])
        publish(folder / f"{args.index:08d}.json", dict(record, content=content))
    result = report(args.run, *history(folder, args.run), base)
    if "outcome" in record:
        result["outcome"] = record["outcome"]
    usage = record.get("trace", {})
    if usage.get("holds") or any(o["result"] != "pass" for o in usage.get("observations", [])):
        result["maintenance_review"] = {"runs": {selection["workflow"]: [args.run]}}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    view = sub.add_parser("structure")
    view.add_argument("space", nargs="?")
    view.add_argument("--task")
    view.add_argument("--checkout", action="store_true")
    transfer = sub.add_parser("handoff")
    transfer.add_argument("run")
    transfer.add_argument("target")
    decision = sub.add_parser("decide")
    decision.add_argument("space")
    decision.add_argument("--approve")
    decision.add_argument("--broaden", action="store_true")
    for command in ("recall", "impact"):
        lookup = sub.add_parser(command)
        lookup.add_argument("space")
        lookup.add_argument("name")
    daily = sub.add_parser("daily")
    daily.add_argument("space")
    daily.add_argument("--reader", required=True)
    daily.add_argument("--as-of", required=True, help="timezone-aware cutoff for the UTC review day")
    sub.add_parser("create")
    revise = sub.add_parser("revise")
    revise.add_argument("space")
    revise.add_argument("revision", type=int)
    sub.add_parser("preview-adoption").add_argument("--task")
    for command in ("route", "start"):
        route = sub.add_parser(command)
        route.add_argument("space")
        route.add_argument("--factory")
        route.add_argument("--workflow")
        route.add_argument("--resource")
    for command in ("premise", "guard"):
        gate = sub.add_parser(command)
        gate.add_argument("key")
        gate.add_argument("--workflow")
        if command == "guard":
            gate.add_argument("step", choices=gates.STEPS)
    for name in ("resume", "verify"):
        query = sub.add_parser(name)
        query.add_argument("run")
        query.add_argument("--reader")
    for command in ("bind", "save"):
        step = sub.add_parser(command)
        step.add_argument("run")
        step.add_argument("index", type=int)
        step.add_argument("--reader")
        if command == "save":
            step.add_argument("step", choices=list(NEXT)[1:])
            step.add_argument("--deliver-to", metavar="WORKFLOW")
            step.add_argument("--outcome", action="store_true", help="record outcome evidence at run close")
            step.add_argument("--trace", action="store_true", help="record structured usage at review")
        else:
            step.set_defaults(step="evidence")
    args = parser.parse_args()
    if args.command in ("premise", "guard"):
        request = None if args.command == "premise" and "/" in args.key else json.load(
            sys.stdin, object_pairs_hook=unique)
        result = guard(args.key, getattr(args, "step", "premise"), request, workflow=args.workflow)
        if args.command == "guard" and result["outcome"] != "READY":
            sys.exit(json.dumps(result))
        return result
    if args.command == "structure":
        return structure(args)
    if args.command == "handoff":
        return handoff(args.run, args.target, json.load(sys.stdin, object_pairs_hook=unique))
    if args.command in ("create", "revise"):
        return configure(args, json.load(sys.stdin, object_pairs_hook=unique))
    if args.command == "preview-adoption":
        return adoption(args.task)
    if args.command in ("save", "resume", "bind", "verify"):
        return advance(args)
    base = space_path(args.space)
    if args.command == "daily":
        import outcome_review
        with control_lock(base, required=True):
            return outcome_review.daily(base, args.reader, args.as_of)
    if args.command == "decide":
        row = json.load(sys.stdin, object_pairs_hook=unique)
        with exclusive(base, wait=True):
            revision, spec = current(base)
            return knowledge.decide(base, revision, spec, row, args.approve, args.broaden)
    revision, spec = current(base)
    if args.command == "recall":
        return knowledge.recall(spec, knowledge.journal(base)[0], args.name)
    if args.command == "impact":
        return knowledge.impact(base, spec, knowledge.journal(base)[0], args.name)
    candidates = select(spec, args)
    if len(candidates) != 1:
        return {"choose": candidates}
    name = candidates[0]
    if args.command == "route":
        return {"workflow": name, "factory": spec["workflows"][name]["factory"], "layout": revision}
    return begin(base, revision, spec, name, json.load(sys.stdin, object_pairs_hook=unique))


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, OverflowError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Workspace stopped: {exc}")
