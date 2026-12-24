"""Opt-in local routing. Run with python3 -I -B. No workspace discovery."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from task import ID, NEXT, directory, history, publish, read, require, text, validate
from bindings import assess
from core_update import exclusive
import knowledge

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
                                                 "voice", "checks", "review_blueprint"])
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
    guide = {key: flow[key] for key in ("voice", "checks", "review_blueprint") if key in flow}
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
    records, allowed = history(folder, key)
    require(not allowed or allowed == ["learning"], "review the source draft before handoff")
    if records[0].get("criteria"):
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


def begin(base, revision, spec, name, brief, token=None, receipt=None, parent=None):
    criteria = {}
    if isinstance(brief, dict) and "criteria" in brief:
        brief = dict(brief)
        criteria = mapping(brief.pop("criteria"))
        require(criteria, "supply at least one project criterion")
    validate("start", brief)
    view = knowledge.recall(spec, knowledge.journal(base)[0], name)
    require(not view["conflicts"], "conflicting decisions, use recall before starting")
    selected = snapshot(spec, name)
    key = base.name + "/" + (token or secrets.token_hex(8))
    folder = directory(base / "runs") / key.split("/")[1]
    first = {"run": key, "step": "start", "content": brief, "layout": revision, "selection": selected,
             "decisions": knowledge.dependencies(view)}
    if criteria:
        checks = set(selected.get("checks", []))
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
    if receipt:
        first["handoff"] = receipt
    # Resolve inputs and Git resources before serializing the final local checks.
    with exclusive(base, wait=True):
        require(current(base)[1] == spec, "layout changed, recheck the selected reader")
        if parent:
            check_knowledge(base, spec, parent)
        check_knowledge(base, spec, first)
        try:
            folder.mkdir(mode=0o700)
        except FileExistsError:
            prior = read(directory(folder) / "00000000.json")
            require(receipt and first == prior, "handoff already started with different inputs")
        else:
            publish(folder / "00000000.json", first)
    return dict(report(key, *history(folder, key)), knowledge=view)


def report(key, records, allowed):
    start = records[0]
    result = {"run": key, "layout": start["layout"], "selection": start["selection"],
              "index": len(records), "next": allowed}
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
    required = set(selection.get("checks", []))
    if "review_blueprint" in selection:
        required.add(selection["review_blueprint"]["check"])
    require(required <= seen, "missing workflow check result")
    results = {o["check"]: o["result"] for o in observations}
    for decision, criterion in start.get("criteria", {}).items():
        require(trace["decisions"].get(decision) == criterion["revision"],
                "cite the applicable project decision")
        for name in criterion["checks"]:
            require(name in results, "missing deliverable check")
            require(results[name] == "pass" or
                    (trace["outcome"] == "held" and name in trace["holds"]),
                    "hold each unverified deliverable by check ID")
    return trace


def advance(args):
    folder = run_folder(args.run)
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
        status = check_knowledge(base, current(base)[1], records[0], False)
        return dict(report(args.run, records, allowed), history=records, **status)
    require(args.index == len(records) and args.step in allowed, "stale or invalid step, resume first")
    sources = records[0]["content"]["sources"]
    resources = records[0]["selection"]["resources"]
    record = {"run": args.run, "step": args.step}
    trace = getattr(args, "trace", False)
    require(not trace or args.step == "reviewed", "record usage at review only")
    selection = records[0]["selection"]
    if args.step == "reviewed" and (selection.get("checks") or selection.get("review_blueprint")
                                    or records[0].get("criteria")):
        require(trace, "record workflow checks with reviewed --trace")
    if args.command == "bind":
        content = json.load(sys.stdin)
        require(isinstance(content, dict), "expected structured evidence")
    elif args.step == "reviewed" and (resources or trace):
        review = json.load(sys.stdin)
        fields(review, ["summary", "checks"] + (["trace"] if trace else []))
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
        content = sys.stdin.read().strip()
    validate(args.step, content, sources)
    with exclusive(base, wait=True):
        check_knowledge(base, current(base)[1], records[0])
        publish(folder / f"{args.index:08d}.json", dict(record, content=content))
    result = report(args.run, *history(folder, args.run))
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
    sub.add_parser("resume").add_argument("run")
    sub.add_parser("verify").add_argument("run")
    for command in ("bind", "save"):
        step = sub.add_parser(command)
        step.add_argument("run")
        step.add_argument("index", type=int)
        if command == "save":
            step.add_argument("step", choices=list(NEXT)[1:])
            step.add_argument("--trace", action="store_true", help="record structured usage at review")
        else:
            step.set_defaults(step="evidence")
    args = parser.parse_args()
    if args.command == "structure":
        return structure(args)
    if args.command == "handoff":
        return handoff(args.run, args.target, json.load(sys.stdin))
    if args.command in ("create", "revise"):
        return configure(args, json.load(sys.stdin))
    if args.command == "preview-adoption":
        return adoption(args.task)
    if args.command in ("save", "resume", "bind", "verify"):
        return advance(args)
    base = space_path(args.space)
    if args.command == "decide":
        row = json.load(sys.stdin)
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
    return begin(base, revision, spec, name, json.load(sys.stdin))


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, OverflowError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Workspace stopped: {exc}")
