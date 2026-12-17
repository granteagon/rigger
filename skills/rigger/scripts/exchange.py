"""Review and exchange data-only Blueprints. No networking or project discovery."""
import argparse
from copy import deepcopy
import difflib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import CORE, compose, fingerprint, portable, unique, validate, version
from contribute import ACTIONS, load
from examples import rehearse
from setup import BUNDLES, ROOT, catalog, manifest
from task import directory, publish, read, require, text
from workspace import check_new_routes, configure, current, fields, identifier, space_path, versions


LIMIT = 256 * 1024


def wire(data):
    return (json.dumps(data, ensure_ascii=False) + "\n").encode("utf-8")


def check(bundle, *, stored=False):
    fields(bundle, ["manifest", "fixture"], ["credit"])
    portable(bundle)
    require(not ACTIONS.search(json.dumps(bundle, ensure_ascii=False)), "remove action instructions")
    plan = validate(bundle["manifest"], compatible=not stored)
    if "credit" in bundle:
        credit = bundle["credit"]
        fields(credit, ["blueprint", "version", "author", "terms", "origin"])
        require(all(map(text, credit.values())) and credit["blueprint"] == plan["id"]
                and credit["version"] == plan["version"], "invalid credit")
    return rehearse(plan, bundle["fixture"], compatible=not stored)


def diff(old, new):
    def lines(obj):
        return json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True).splitlines() if obj else []
    return "\n".join(difflib.unified_diff(lines(old), lines(new), "before", "after", lineterm=""))


def library(create=False):
    home = Path.home()
    require(home.is_absolute(), "expected an absolute home")
    root = home / ".rigger"
    for path in (root, root / "blueprints"):
        if not create and not path.exists() and not path.is_symlink():
            return None
        directory(path, create)
    return path


def entry(key):
    require(identifier(key), "invalid Blueprint ID")
    root = library()
    if not root or not ((root / key).exists() or (root / key).is_symlink()):
        return 0, None
    files = versions(root / key)
    if not files:
        return 0, None
    item = read(files[-1])
    # Older library entries must remain listable and replaceable after a Core upgrade.
    check(item, stored=True)
    require(item["manifest"]["id"] == key, "library identity mismatch")
    return len(files), item


def inventory():
    root = library()
    local = {}
    if root:
        for path in sorted(root.iterdir()):
            _, item = entry(path.name)
            if item:
                local[path.name] = item["manifest"]["version"]
    return {"installed": catalog(), "local": local}


def store(operation, bundle, approval):
    example = check(bundle)
    plan = bundle["manifest"]
    key = plan["id"]
    index, old = entry(key)
    require((operation == "add") == (old is None), "use add for new IDs and update for existing ones")
    if old:
        before = old["manifest"]
        require(before["workflow"]["id"] == plan["workflow"]["id"]
                and version(plan["version"]) > version(before["version"]),
                "preserve workflow identity and increase the version")
        require("credit" not in old or "credit" in bundle, "preserve attribution")
    token = fingerprint([CORE, operation, index, old, bundle])
    if approval is None:
        return {"digest": token, "diff": diff(old, bundle), "example": example,
                "workspace_changed": False}
    require(approval == token, "stale library preview")
    folder = directory(library(True) / key, True)
    publish(folder / f"{index + 1:08d}.json", bundle)
    return {"id": key, "version": plan["version"], "workspace_changed": False}


def installed_base(spec, flow, workflow):
    # Only take public text from the installation itself. A pin is not a trust signal.
    pinned = spec.get("blueprints", {}).get(flow["factory"], {}).get("manifest")
    if pinned:
        for name in sorted(set(catalog()) - BUNDLES.keys()):
            plan = manifest(name)
            if plan == pinned and plan["workflow"]["id"] == workflow:
                bundle = {"manifest": plan, "fixture": load(ROOT / "fixtures" / (name + ".json"))}
                credit = ROOT / "credits" / (name + ".json")
                if credit.exists():
                    bundle["credit"] = load(credit)
                return bundle
    return None


def export(space, workflow, edits, approval):
    fields(edits, [], ["template", "purpose", "version", "questions", "verification"])
    revision, spec = current(space_path(space))
    require(identifier(workflow) and workflow in spec["workflows"], "unknown workflow")
    flow = spec["workflows"][workflow]
    public = installed_base(spec, flow, workflow)
    base = edits.get("template", public)
    omissions = ["owners", "paths", "credentials", "access", "run history", "decisions",
                 "handoffs", "local skill bindings"]
    resources = list(flow.get("uses", {}).values())
    result = {"omitted": omissions, "unresolved": [], "review_required": True,
              "source_slots": len(resources), "local_skills_removed": len(flow.get("specialists", [])),
              "local_checks_removed": sum(len(item["checks"]) for item in resources)}
    gaps = result["unresolved"]
    if base is None:
        gaps.append("Supply a sanitized template with a runnable synthetic fixture.")
    else:
        check(base)
    if not base or flow["purpose"] != base["manifest"]["workflow"]["purpose"]:
        if "purpose" not in edits:
            gaps.append("Rewrite the local purpose in portable language.")
    questions = edits.get("questions", [])
    require(isinstance(questions, list) and all(map(text, questions)), "provide source questions")
    if len(questions) != len(resources):
        gaps.append("Supply one public question per local resource, in definition order.")
    if result["local_checks_removed"] and "verification" not in edits:
        gaps.append("Replace local checks with portable verification steps.")
    if gaps:
        require(approval is None, "resolve redactions before export")
        return result
    bundle = deepcopy(base)
    plan, fixture = bundle["manifest"], bundle["fixture"]
    plan["workflow"]["purpose"] = edits.get("purpose", plan["workflow"]["purpose"])
    if "verification" in edits:
        plan["verification"] = edits["verification"]
    for index, question in enumerate(questions, 1):
        slot = f"source-{index}"
        require(slot not in plan["sources"], "source placeholder collision")
        plan["sources"][slot] = question
        fixture["sources"].append(slot)
    if plan != base["manifest"] or "version" in edits:
        require(version(edits.get("version")) > version(plan["version"]),
                "provide a higher version for the customized definition")
        plan["version"] = fixture["version"] = edits["version"]
        if "credit" in bundle:
            bundle["credit"]["version"] = edits["version"]
    check(bundle)
    require(len(wire(bundle)) <= LIMIT, "export exceeds recipient limit of 256 KiB")
    token = fingerprint([CORE, space, revision, spec, workflow, edits, bundle])
    if approval is None:
        # Review the complete outgoing payload, including unchanged starter fields.
        return dict(result, digest=token, diff=diff(None, bundle), changes=diff(public, bundle))
    require(approval == token, "stale export preview")
    return bundle


def use(key, space, packet, approval):
    fields(packet, [], ["skills", "connections"])
    _, bundle = entry(key)
    require(bundle, "unknown local Blueprint")
    check(bundle)
    report, spec = compose(dict(packet, blueprints=[bundle["manifest"]]), space)
    previous = current(space_path(space))[1] if space else {}
    if space:
        check_new_routes(space_path(space), previous, spec)
    prior = previous.get("blueprints", {}).get(key, {}).get("manifest")
    report["diff"] = diff(prior, bundle["manifest"])
    if "digest" in report:
        report["digest"] = fingerprint(["use", report["digest"], bundle])
    if approval is None:
        return report
    require(report.get("digest") == approval, "blocked, unchanged or stale adoption")
    target = SimpleNamespace(command="revise" if space else "create", space=space, revision=report["revision"])
    return configure(target, spec, importing=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("demo").add_argument("key")
    for name in ("add", "update", "export", "use"):
        action = sub.add_parser(name)
        action.add_argument("--apply")
        if name == "export":
            action.add_argument("space")
            action.add_argument("workflow")
        if name == "use":
            action.add_argument("key")
            action.add_argument("--space")
    args = parser.parse_args()
    if args.command == "list":
        return inventory()
    if args.command == "demo":
        _, bundle = entry(args.key)
        require(bundle, "unknown local Blueprint")
        return check(bundle)
    raw = sys.stdin.buffer.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "bundle exceeds 256 KiB")
    packet = json.loads(raw.decode() if raw.strip() else "{}", object_pairs_hook=unique)
    if args.command == "export":
        return export(args.space, args.workflow, packet, args.apply)
    if args.command == "use":
        return use(args.key, args.space, packet, args.apply)
    return store(args.command, packet, args.apply)


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(wire(main()))
    except (OSError, ValueError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Blueprint exchange stopped: {exc}")
