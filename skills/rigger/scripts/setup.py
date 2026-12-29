"""Optional private setup. Read choices from stdin and never run a workflow."""
import argparse
import json
from pathlib import Path
import re
import secrets
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from activation import MODES
from blueprint import CORE, compose, fingerprint, load, unique, validate
from maturity import decision, register
from task import ID, directory, publish, read, require, text
from workspace import SPACE, configure, current, fields, identifier, space_path, strings

ROOT = Path(__file__).resolve().parents[1]
BUNDLES = {
    "solo-founder": ["business-strategy", "product-management", "engineering", "marketing"],
    "print-shop": ["print-design", "packing", "customer-care"],
}


def catalog():
    return sorted([p.stem for p in (ROOT / "blueprints").glob("*.json")
                   if identifier(p.stem) and p.is_file() and not p.is_symlink()] + list(BUNDLES))


def expand(names):
    require(strings(names) and names and set(names) <= set(catalog()), "unknown or repeated starter")
    return list(dict.fromkeys(item for name in names for item in BUNDLES.get(name, [name])))


def manifest(name):
    require(identifier(name), "invalid starter")
    path = ROOT / "blueprints" / (name + ".json")
    require(not path.is_symlink(), "unexpected starter link")
    return validate(json.loads(path.read_bytes(), object_pairs_hook=unique))


def starter(name):
    require(name in catalog() and name not in BUNDLES, "choose one bundled starter")
    bundle = {"manifest": manifest(name), "fixture": load(ROOT / "fixtures" / (name + ".json"))}
    credit = ROOT / "credits" / (name + ".json")
    if credit.exists() or credit.is_symlink():
        bundle["credit"] = load(credit)
    return bundle


def choice(data):
    fields(data, [], ["outcome", "starters", "space"])
    if "space" in data:
        require(text(data["space"]) and re.fullmatch(SPACE, data["space"]), "invalid workspace")
    if "starters" in data:
        require("outcome" not in data, "choose starters or a single outcome")
        expand(data["starters"])
    else:
        require(text(data.get("outcome")) and len(data["outcome"]) <= 500, "describe one short outcome")
    return data


def preview(data, inventory, draft):
    space = data.get("space")
    if "starters" in data:
        bundles = [starter(name) for name in expand(data["starters"])]
        records = register()
        plans = [item["manifest"] for item in bundles]
        report, spec = compose(dict(inventory, blueprints=plans), space)
        for row, plan, bundle in zip(report["plans"], plans, bundles):
            row["maturity"] = decision(bundle, records)
            row.update(first_task=plan["examples"][0], learning=plan["learning"],
                       required=plan["required"], optional=plan["optional"])
        report["new_skills"] = report["missing_required"]
    else:
        require(not inventory, "a single outcome needs no inventory")
        revision, spec = current(space_path(space)) if space else (
            0, {"name": "My tasks", "factories": {}, "workflows": {}})
        require("personal" not in spec["factories"] and "first-task" not in spec["workflows"],
                "personal workflow already exists")
        spec["factories"]["personal"] = {"owner": "Local owner"}
        spec["workflows"]["first-task"] = {"factory": "personal", "purpose": data["outcome"]}
        report = {"workspace": space, "revision": revision, "ready": True, "changed": True,
                  "plans": [{"id": "personal", "workflow": "first-task", "purpose": data["outcome"],
                             "first_task": data["outcome"], "sources": {"brief": "Supply the task material."}}],
                  "reused": {}, "new_skills": [], "missing_connections": [], "missing_optional": []}
    report.update(privacy="Private local workspace only", activations=[],
                  approvals=["Confirm the layout before saving.", "Approve external actions separately."])
    if report["ready"] and report["changed"]:
        report["digest"] = fingerprint([CORE, data, inventory, draft, report, spec])
    return report, spec


def drafts(create=False):
    home = Path.home()
    require(home.is_absolute(), "expected an absolute home directory")
    return directory(directory(home / ".rigger", create) / "setup", create)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("options", "skip", "pause", "preview"):
        sub.add_parser(name)
    sub.add_parser("cancel").add_argument("draft", nargs="?")
    sub.add_parser("resume").add_argument("draft")
    apply = sub.add_parser("apply")
    apply.add_argument("digest")
    apply.add_argument("--draft")
    args = parser.parse_args()
    if args.command == "options":
        return {"default": "Start one task with supplied material", "custom": "Describe an outcome",
                "activation": {"recommended": MODES[0], "choices": MODES},
                "advisor": "Tell me what you want to do and I'll suggest a setup.",
                "starters": catalog(), "optional": ["skip", "pause", "resume", "cancel"]}
    draft = getattr(args, "draft", None)
    if draft:
        require(re.fullmatch(ID, draft), "invalid draft ID")
        path = drafts() / (draft + ".json")
        data = read(path)
        if args.command == "cancel":
            path.unlink()
    if args.command in ("skip", "cancel"):
        return {"status": args.command, "workspace_changed": False}
    raw = sys.stdin.buffer.read(262145)
    require(len(raw) <= 262144, "setup input too large")
    packet = json.loads(raw.decode() if raw.strip() else "{}", object_pairs_hook=unique)
    if args.command == "pause":
        data = choice(packet)
        key = secrets.token_hex(8)
        publish(drafts(True) / (key + ".json"), data)
        return {"draft": key}
    if draft:
        choice(data)
        fields(packet, [], ["skills", "connections"])
    else:
        fields(packet, ["choice"], ["skills", "connections"])
        data = choice(packet.pop("choice"))
    report, spec = preview(data, packet, draft)
    if args.command != "apply":
        return report
    require(report.get("digest") == args.digest, "blocked, unchanged or stale setup")
    target = SimpleNamespace(command="revise" if data.get("space") else "create",
                             space=data.get("space"), revision=report["revision"])
    return configure(target, spec, importing=True)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Setup stopped: {exc}")
