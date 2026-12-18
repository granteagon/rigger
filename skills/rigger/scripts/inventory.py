"""Show Rigger's available Blueprints and configured workflows, offline and read-only."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import CORE, unique, validate
from exchange import entry, library
from factory_upgrade import read as markdown, resolve
from inspect_core import extensions
from setup import BUNDLES, catalog, manifest
from task import ID, directory, read, require, text
from workspace import SPACE, adoption, current, git, identifier, space_path

# Catalogs are prose. Recognize explicit skill references only, never interpret
# descriptions as commands or follow arbitrary Markdown links.
SIBLING = re.compile(r'\(\.\./([a-z][a-z0-9_-]{0,63})/SKILL\.md\)')
PERSONAL = re.compile(r'~/(?:\.agents|\.codex)/skills/([a-z][a-z0-9_-]{0,63})/SKILL\.md\b')
INVALID = (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError, OverflowError)


def blueprint(plan):
    return {k: plan[k] for k in ("id", "version", "workflow", "required", "optional")}


def available(warnings):
    bundled = {key: blueprint(manifest(key)) for key in catalog() if key not in BUNDLES}
    local = {}
    try:
        root = library()
        for path in sorted(root.iterdir()) if root else ():
            try:
                _, item = entry(path.name)
                if item:
                    local[path.name] = blueprint(item["manifest"])
            except INVALID:
                warnings.append("Unreadable local Blueprint" +
                                (" " + path.name if identifier(path.name) else ""))
    except INVALID:
        warnings.append("Local Blueprint library unavailable")
    return {"bundled": bundled, "bundles": BUNDLES, "local": local}


def repository(warnings):
    try:
        root = Path(git(Path.cwd(), "--show-toplevel")).resolve()
        state = Path(git(root, "--path-format=absolute", "--git-common-dir")).resolve() / "rigger"
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None
    require(not state.is_symlink(), "linked state")
    pointer = state / "factory.json"
    if not pointer.exists() and not pointer.is_symlink():
        return None
    info = json.loads(markdown(pointer), object_pairs_hook=unique)
    delivery, index = resolve(info, state, root, CORE["factory_contract"])
    sources = markdown(delivery) + "\n" + markdown(index)
    references = set(PERSONAL.findall(sources))
    skills, spaces = [], {}
    for name in sorted(set(SIBLING.findall(sources)) - {delivery.parent.name}):
        folder = delivery.parent.parent / name
        try:
            require(not folder.is_symlink(), "linked skill")
            markdown(folder / "SKILL.md")
            skills.append(name)
            # A tracked definition must never select private workspaces or
            # cause a lookup in the user's personal skill directories.
            if info["mode"] == "private":
                extra = folder / "catalog.md"
                if extra.exists() or extra.is_symlink():
                    references.update(PERSONAL.findall(markdown(extra)))
        except INVALID:
            warnings.append(f"Check skill or catalog for {name}")
    if info["mode"] == "private":
        for name in [delivery.parent.name, *skills]:
            link = delivery.parent.parent / name / "space.json"
            try:
                if link.exists() or link.is_symlink():
                    data = read(link)
                    require(re.fullmatch(SPACE, data["workspace"]) and
                            type(data["revision"]) is int and data["revision"] > 0, "bad link")
                    spaces[name] = {"workspace": data["workspace"], "revision": data["revision"]}
            except INVALID:
                warnings.append(f"Invalid workspace link for {name}")
    return {"mode": info["mode"], "contract": info.get("contract_version"),
            "delivery": delivery.parent.name, "specialists": skills,
            "skill_references": sorted(references), "links": spaces}


def workspace(key):
    revision, spec = current(space_path(key))
    factories = {}
    for name, owner in sorted(spec["factories"].items()):
        row = factories[name] = {**owner, "workflows": {}}
        pin = spec.get("blueprints", {}).get(name)
        if pin:
            plan = validate(pin["manifest"], compatible=False)
            require(plan["id"] == name, "wrong Blueprint identity")
            row["blueprint"] = blueprint(plan)
    for name, flow in sorted(spec["workflows"].items()):
        factories[flow["factory"]]["workflows"][name] = {
            "purpose": flow["purpose"], "specialists": flow.get("specialists", []),
            "resources": {k: v["access"] for k, v in flow.get("uses", {}).items()},
            "handoffs": sorted(flow.get("handoffs", {}))}
    return {"name": spec["name"], "revision": revision, "factories": factories,
            "disciplines": sorted({f["discipline"] for f in factories.values() if "discipline" in f}),
            "specialists": sorted(spec.get("specialists", {}))}


def private_ids(kind, pattern, warnings):
    home = Path.home()
    require(home.is_absolute(), "expected absolute home")
    try:
        folder = directory(directory(home / ".rigger") / kind)
        return sorted(p.name for p in folder.iterdir() if re.fullmatch(pattern, p.name))
    except FileNotFoundError:
        return []
    except INVALID:
        warnings.append(f"Cannot inspect private {kind}")
        return []


def inventory(args):
    warnings = []
    result = {"core": CORE["version"], "contract": CORE["factory_contract"],
              "blueprints": available(warnings), "repository": None,
              "workspaces": {}, "tasks": {}, "warnings": warnings}
    if args.personal:
        try:
            content = extensions() or ""
            # Report explicit skill mentions, never the surrounding instructions.
            mentions = re.findall(r"`\$([a-z][a-z0-9_-]{0,63})`", content)
            result["personal_references"] = sorted((set(mentions) | set(PERSONAL.findall(content))) - {"rigger"})
        except INVALID:
            warnings.append("Cannot verify personal extensions")
    if args.space:
        require(re.fullmatch(SPACE, args.space), "invalid workspace ID")
        result["workspaces"][args.space] = workspace(args.space)
        return result
    try:
        result["repository"] = repository(warnings)
    except INVALID:
        warnings.append("Cannot verify the current factory pointer or its bindings")
    links = (result["repository"] or {}).get("links", {})
    keys = {link["workspace"] for link in links.values()}
    if args.all:
        keys.update(private_ids("workspaces", SPACE, warnings))
        for key in private_ids("tasks", ID, warnings):
            try:
                workflow = adoption(key)["workflow"]
                require(text(workflow), "invalid workflow")
                result["tasks"][key] = workflow
            except INVALID:
                warnings.append(f"Cannot verify task factory {key}")
    for key in sorted(keys):
        try:
            result["workspaces"][key] = workspace(key)
        except INVALID:
            warnings.append(f"Cannot verify workspace {key}")
    for name, link in links.items():
        space = result["workspaces"].get(link["workspace"])
        if space and link["revision"] != space["revision"]:
            warnings.append(f"{name} links to revision {link['revision']}, showing current revision {space['revision']}")
    return result


def names(items):
    return ", ".join(items) or "none"


def tree(data):
    yield f"Rigger Core {data['core']} · factory contract {data['contract']}"
    if "personal_references" in data:
        yield "Personal extension references · " + names(data["personal_references"])
    repo = data["repository"]
    if repo:
        yield f"Repository factory · {repo['delivery']} ({repo['mode']}, contract {repo['contract'] or 'legacy'})"
        yield "  Project skills · " + names(repo["specialists"])
        yield "  Personal skill references · " + names(repo["skill_references"])
        for name, link in repo["links"].items():
            yield f"  {name} → {link['workspace']}"
    elif not data["workspaces"]:
        yield "No verified repository factory"
    for key, space in data["workspaces"].items():
        yield ""
        yield f"Workspace · {space['name']} ({key}, revision {space['revision']})"
        yield "  Specialist roles · " + names(space["specialists"])
        for group in [*space["disciplines"], None]:
            rows = [(k, v) for k, v in space["factories"].items() if v.get("discipline") == group]
            if not rows:
                continue
            yield "  " + ("Discipline · " + group if group else "No discipline assigned")
            for name, row in rows:
                pin = row.get("blueprint")
                source = f" · Blueprint {pin['id']} {pin['version']}" if pin else ""
                yield f"    Factory · {name} · {row['owner']}{source}"
                for workflow, flow in row["workflows"].items():
                    yield f"      {workflow} · {flow['purpose']}"
                    if flow["specialists"]:
                        yield "        Roles · " + names(flow["specialists"])
                    if flow["resources"]:
                        yield "        Resources · " + names(f"{k} ({v})" for k, v in flow["resources"].items())
                    if flow["handoffs"]:
                        yield "        Hands off to → " + names(flow["handoffs"])
    if data["tasks"]:
        yield ""
    for key, workflow in data["tasks"].items():
        yield f"Task factory · {key} → {workflow}"
    for kind, title in (("bundled", "Bundled Blueprints"), ("local", "Local Blueprints")):
        plans = data["blueprints"][kind]
        yield ""
        yield f"{title} ({len(plans)})"
        for key, plan in plans.items():
            alias = f" ({plan['id']})" if plan["id"] != key else ""
            line = f"  {key}{alias} {plan['version']} → {plan['workflow']['id']}"
            for field in ("required", "optional"):
                if plan[field]:
                    line += f" · {field} {names(plan[field])}"
            yield line
    yield ""
    yield "Starter bundles"
    for key, items in data["blueprints"]["bundles"].items():
        yield f"  {key} → {names(items)}"
    for warning in data["warnings"]:
        yield "Warning · " + warning


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--space", help="inspect one workspace instead of the checkout")
    scope.add_argument("--all", action="store_true", help="include all private workspaces and task factories")
    parser.add_argument("--personal", action="store_true", help="include skill names mentioned in personal extensions")
    parser.add_argument("--workflow", help="inspect one authorized workflow within --space")
    parser.add_argument("--reader", action="append", help="restrict output to one authorized workflow")
    parser.add_argument("--run", help="inspect a workspace run for the selected reader")
    parser.add_argument("--compare", help="compare --run with another run of this workflow")
    parser.add_argument("--catalog", action="store_true", help="read verified skill matches from stdin")
    parser.add_argument("--json", action="store_true", help="return structured data")
    try:
        args = parser.parse_args()
        if args.reader is not None:
            require(len(args.reader) == 1 and identifier(args.reader[0]) and args.space
                    and args.workflow in (None, args.reader[0]), "select one authorized workflow")
            args.workflow = args.reader[0]
        if args.workflow or args.catalog or args.run or args.compare:
            from inspection import inspect
            catalog_data = json.load(sys.stdin, object_pairs_hook=unique) if args.catalog else None
            print(json.dumps(inspect(args, catalog_data), ensure_ascii=False, indent=2))
            sys.exit(0)
        data = inventory(args)
        if args.json:
            print(json.dumps(data))
        else:
            for line in tree(data):
                print("".join(c if c.isprintable() else " " for c in line))
    except INVALID:
        sys.exit("Inventory failed. Check the selected workspace and installed package.")
