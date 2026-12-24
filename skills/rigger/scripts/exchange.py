"""Review and exchange data-only Blueprints. No networking or project discovery."""
import argparse
from copy import deepcopy
import difflib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import ACTIONS, CORE, compose, fingerprint, portable, unique, validate, version
from maturity import LEVELS, decision, packet as review_packet, register
from core_update import exclusive
from examples import rehearse
from setup import BUNDLES, catalog, expand, manifest, starter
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


def library(create=False, *, area="blueprints"):
    home = Path.home()
    require(home.is_absolute(), "expected an absolute home")
    root = home / ".rigger"
    for path in (root, root / area):
        if not create and not path.exists() and not path.is_symlink():
            return None
        directory(path, create)
    return path


def archive(key, create=False):
    root = library(create, area="blueprint-history")
    if not root or (not create and not (root / key).exists() and not (root / key).is_symlink()):
        return None
    return directory(root / key, create)


class LibraryConflict(ValueError):
    """Both the activity copy and its legacy source have changed."""


def revision(key):
    require(identifier(key), "invalid Blueprint ID")
    history = archive(key)
    epochs = sorted(history.iterdir()) if history else []
    for number, path in enumerate(epochs, 1):
        require(directory(path).name == f"{number:08d}", "missing library history")
    root = library()
    if not root or not ((root / key).exists() or (root / key).is_symlink()):
        return (len(epochs), 0, 0), None
    folder = root / key
    legacy = versions(folder)
    # Core 1.3 sees only direct JSON children. Once an entry forks, keep
    # every subsequent revision together, even if it drops its activities.
    nested = folder / "activities"
    newer = versions(nested) if nested.exists() or nested.is_symlink() else []
    index = (len(epochs), len(legacy), len(newer))
    if newer:
        record = read(newer[-1])
        fields(record, ["legacy_revisions", "bundle"])
        if record["legacy_revisions"] != len(legacy):
            raise LibraryConflict(f"library conflict for {key}: an older Core changed the original copy")
        item = record["bundle"]
    elif legacy:
        item = read(legacy[-1])
    else:
        return index, None
    # Older library entries must remain listable and replaceable after a Core upgrade.
    check(item, stored=True)
    require(item["manifest"]["id"] == key, "library identity mismatch")
    return index, item


def entry(key):
    (_, legacy, newer), item = revision(key)
    return legacy + newer, item


def local_bundles(conflicts):
    root = library()
    for path in sorted(root.iterdir()) if root else ():
        try:
            _, item = entry(path.name)
        except LibraryConflict:
            conflicts.append(path.name)
            continue
        if item:
            yield path.name, item


def inventory():
    conflicts = []
    result = {"installed": catalog(), "local": {k: p["manifest"]["version"] for k, p in local_bundles(conflicts)}}
    if conflicts:
        result["conflicts"] = conflicts
    return result


def browse(query=None, level=None, verified=False):
    records = register()

    def words(value):
        return value.casefold().replace("-", " ").replace("_", " ").split()

    wanted = words(query) if query is not None else []
    require(query is None or wanted, "provide a search term")

    def matches(values):
        terms = " ".join(words(" ".join(values)))
        return all(term in terms for term in wanted)

    def results(plans):
        found = {}
        for name, bundle in plans:
            plan = bundle["manifest"]
            rating = decision(bundle, records)
            if (level and rating["level"] != level) or (verified and not rating["verified"]):
                continue
            flow = plan["workflow"]
            activities = plan.get("activities", {})
            if matches([name, plan["id"], flow["id"], flow["purpose"], *plan["examples"],
                        *plan["required"], *plan["optional"], *plan["sources"], *activities,
                        *(activity["when"] for activity in activities.values())]):
                found[name] = {k: plan[k] for k in ("id", "version", "workflow", "required", "optional")}
                found[name]["maturity"] = rating
        return found

    bundled = results((k, starter(k)) for k in catalog() if k not in BUNDLES)
    bundles = {} if level or verified else {k: members for k, members in BUNDLES.items()
               if matches([k]) or any(name in bundled for name in members)}
    conflicts = []
    result = {"bundled": bundled, "bundles": bundles, "local": results(local_bundles(conflicts))}
    if conflicts:
        result["conflicts"] = conflicts
    return result


def audit():
    records = register()
    results = {}
    for name in catalog():
        if name in BUNDLES:
            continue
        bundle = starter(name)
        check(bundle)
        key = bundle["manifest"]["id"]
        row = decision(bundle, records)
        require(row["level"] in LEVELS, f"missing or stale Board decision for {name}")
        results[name] = dict(row, id=key)
    require(len(results) == len(records) and {r["id"] for r in results.values()} == set(records),
            "orphaned or duplicate Board decision")
    return results


def show(key, local, review=False):
    if local:
        _, item = entry(key)
        require(item, "unknown local Blueprint")
        items = [item]
    else:
        items = [starter(name) for name in expand([key])]
    rows = []
    for item in items:
        row = {"manifest": item["manifest"], "example": check(item)}
        if review:
            row["review"] = review_packet(item)
        else:
            row["maturity"] = decision(item)
        if "credit" in item:
            row["credit"] = item["credit"]
        rows.append(row)
    return {"origin": "local" if local else "bundled", "name": key, "blueprints": rows}


def edited(old, edits):
    fields(edits, ["version"], ["purpose", "verification", "learning"])
    require(len(edits) > 1, "supply a purpose, verification or learning change")
    bundle = deepcopy(old)
    plan = bundle["manifest"]
    for item in bundle.values():
        item["version"] = edits["version"]
    if "purpose" in edits:
        plan["workflow"]["purpose"] = edits["purpose"]
    for key in ("verification", "learning"):
        if key in edits:
            plan[key] = edits[key]
    return bundle


def library_digest(operation, index, *values):
    return fingerprint([CORE, str(Path.home().resolve()), operation, index, *values])


def store(operation, packet, approval, name=None):
    if operation in ("add", "update", "install"):
        bundle = starter(name) if operation == "install" else packet
        example = check(bundle)
        key = bundle["manifest"]["id"]
        index, old = revision(key)
        require((operation != "update") == (old is None), "use add for new IDs and update for existing ones")
    else:
        key = name
        index, old = revision(key)
        require(old, "unknown local Blueprint")
        if operation == "uninstall":
            bundle, example = None, None
        else:
            bundle = edited(old, packet) if operation == "edit" else old
            example = check(bundle)
    plan = (bundle or old)["manifest"]
    if operation in ("update", "edit"):
        before = old["manifest"]
        require(before["workflow"]["id"] == plan["workflow"]["id"]
                and version(plan["version"]) > version(before["version"]),
                "preserve workflow identity and increase the version")
        require("credit" not in old or "credit" in bundle, "preserve attribution")
    if operation in ("share", "install", "edit"):
        require(len(wire(bundle)) <= LIMIT, "bundle exceeds recipient limit of 256 KiB")
    rating = decision(bundle or old)
    token = library_digest(operation, index, name, old, bundle, rating, packet if operation == "edit" else None)
    result = {"id": key, "version": plan["version"], "workspace_changed": False}
    if operation == "uninstall":
        result.update(uninstalled=approval is not None, history_retained=True)
    if approval is None:
        return dict(result, digest=token, diff=diff(None if operation == "share" else old, bundle),
                    example=example, maturity=rating, review_required=True)
    require(approval == token, "stale library preview")
    if operation == "share":
        return bundle
    with exclusive(directory(Path.home() / ".rigger", True), wait=True):
        require(revision(key) == (index, old), "stale library preview")
        epoch, legacy, newer = index
        folder = library(True) / key
        if operation == "uninstall":
            folder.rename(archive(key, True) / f"{epoch + 1:08d}")
        else:
            directory(folder, True)
            if newer or "activities" in plan or bundle["fixture"]["rule"] == "activity-plan":
                target = directory(folder / "activities", True)
                publish(target / f"{newer + 1:08d}.json", {"legacy_revisions": legacy, "bundle": bundle})
            else:
                publish(folder / f"{legacy + 1:08d}.json", bundle)
    return result


def installed_base(spec, flow, workflow):
    # Only take public text from the installation itself. A pin is not a trust signal.
    pinned = spec.get("blueprints", {}).get(flow["factory"], {}).get("manifest")
    if pinned:
        for name in sorted(set(catalog()) - BUNDLES.keys()):
            plan = manifest(name)
            if plan == pinned and plan["workflow"]["id"] == workflow:
                return starter(name)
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
    index, bundle = revision(key)
    require(bundle, "unknown local Blueprint")
    check(bundle)
    report, spec = compose(dict(packet, blueprints=[bundle["manifest"]]), space)
    previous = current(space_path(space))[1] if space else {}
    if space:
        check_new_routes(space_path(space), previous, spec)
    prior = previous.get("blueprints", {}).get(key, {}).get("manifest")
    report["maturity"] = decision(bundle)
    report["diff"] = diff(prior, bundle["manifest"])
    if "digest" in report:
        report["digest"] = library_digest("use", index, report["digest"], bundle, report["maturity"])
    if approval is None:
        return report
    require(report.get("digest") == approval, "blocked, unchanged or stale adoption")
    target = SimpleNamespace(command="revise" if space else "create", space=space, revision=report["revision"])
    with exclusive(directory(Path.home() / ".rigger"), wait=True):
        require(revision(key) == (index, bundle), "stale adoption")
        return configure(target, spec, importing=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("demo").add_argument("key")
    sub.add_parser("audit")
    for name in ("browse", "search"):
        listing = sub.add_parser(name)
        if name == "search":
            listing.add_argument("query")
        filters = listing.add_mutually_exclusive_group()
        filters.add_argument("--level", type=str.title, choices=(*LEVELS, "Unreviewed"))
        filters.add_argument("--verified", action="store_true")
    for name in ("show", "review"):
        details = sub.add_parser(name)
        details.add_argument("key")
        details.add_argument("--local", action="store_true")
    for name in ("add", "update", "export", "use", "install", "edit", "uninstall", "share"):
        action = sub.add_parser(name)
        action.add_argument("--apply")
        if name == "export":
            action.add_argument("space")
            action.add_argument("workflow")
        if name in ("use", "install", "edit", "uninstall", "share"):
            action.add_argument("key")
        if name == "use":
            action.add_argument("--space")
    args = parser.parse_args()
    if args.command == "list":
        return inventory()
    if args.command in ("browse", "search"):
        return browse(getattr(args, "query", None), args.level, args.verified)
    if args.command == "audit":
        return audit()
    if args.command in ("show", "review"):
        return show(args.key, args.local, args.command == "review")
    if args.command in ("install", "share", "uninstall"):
        return store(args.command, None, args.apply, args.key)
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
    return store(args.command, packet, args.apply, getattr(args, "key", None))


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(wire(main()))
    except (OSError, ValueError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Blueprint exchange stopped: {exc}")
