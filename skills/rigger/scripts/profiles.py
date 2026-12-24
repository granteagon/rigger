"""Draft private skill preferences and match a task against a fresh host inventory."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import activity_roles, fingerprint, portable, unique, valid_provider, validate
from exchange import LIMIT, entry, library_digest
from setup import manifest
from task import directory, publish, read, require, text
from workspace import fields, identifier, mapping, versions


def latest(key, create=False):
    root = Path.home()
    require(root.is_absolute() and identifier(key), "expected a private profile ID")
    for part in (".rigger", "blueprint-profiles", key):
        root = root / part
        if not create and not root.exists() and not root.is_symlink():
            return root, 0, None
        directory(root, create)
    files = versions(root)
    return root, len(files), read(files[-1]) if files else None


def choices(plan, skills, *, overrides=False):
    roles = set(plan["required"] + plan["optional"])
    require(mapping(skills).keys() <= roles, "skill outside the selected Blueprint")
    require(all(valid_provider(value) or (overrides and value is None) for value in skills.values()),
            "expected local skill IDs")
    portable(skills)
    return skills


def draft(plan, packet, approval):
    fields(packet, ["skills"])
    key = plan["id"]
    proposed = {"blueprint": key, "version": plan["version"], "manifest": fingerprint(plan),
                "skills": choices(plan, packet["skills"])}
    _, index, prior = latest(key)
    require(prior != proposed, "unchanged profile")
    digest = library_digest("profile", index, prior, proposed)
    if approval is None:
        return {"previous": prior, "draft": proposed, "digest": digest, "activations": []}
    require(approval == digest, "stale profile preview")
    root, current, _ = latest(key, True)
    require(current == index, "profile changed during save")
    publish(root / f"{index + 1:08d}.json", proposed)
    return {"blueprint": key, "revision": index + 1, "activations": []}


def match(plan, packet, mine):
    fields(packet, ["available"], ["skills", "overrides", "activities"])
    if mine:
        require("skills" not in packet, "choose saved or supplied preferences")
        _, index, profile = latest(plan["id"])
        require(profile, "no personal profile")
        fields(profile, ["blueprint", "version", "manifest", "skills"])
        require(profile["blueprint"] == plan["id"] and profile["version"] == plan["version"]
                and profile["manifest"] == fingerprint(plan), "Blueprint changed, review your profile")
        skills = choices(plan, profile["skills"])
    else:
        index = None
        skills = choices(plan, packet.get("skills", {}))
    skills.update(choices(plan, packet.get("overrides", {}), overrides=True))
    available = packet["available"]
    require(isinstance(available, list) and all(map(text, available)), "invalid host inventory")
    counts = Counter(available)
    roles = plan["required"] + plan["optional"]
    if "activities" in packet:
        roles = list(dict.fromkeys(plan["required"] + activity_roles(plan, packet["activities"])))
    selected, missing, ambiguous = {}, [], []
    for role in roles:
        provider = skills.get(role)
        if not counts[provider]:
            missing.append(role)
        elif counts[provider] > 1:
            ambiguous.append(role)
        else:
            selected[role] = provider
    return {"blueprint": plan["id"], "version": plan["version"], "profile_revision": index,
            "skills": selected, "missing": missing, "ambiguous": ambiguous,
            "required_gaps": [role for role in plan["required"] if role not in selected],
            "activations": []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("draft", "match", "show"):
        cmd = sub.add_parser(name)
        cmd.add_argument("key")
        if name != "show":
            cmd.add_argument("--local", action="store_true")
        if name == "draft":
            cmd.add_argument("--apply")
        if name == "match":
            cmd.add_argument("--mine", action="store_true")
    args = parser.parse_args()
    require(identifier(args.key), "invalid Blueprint name")
    if args.command == "show":
        _, index, profile = latest(args.key)
        require(profile, "no personal profile")
        return {"revision": index, "draft": profile}
    if args.local:
        _, bundle = entry(args.key)
        require(bundle, "unknown local Blueprint")
        plan = validate(bundle["manifest"])
    else:
        plan = manifest(args.key)
    raw = sys.stdin.buffer.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "profile input too large")
    packet = json.loads(raw.decode() if raw.strip() else "{}", object_pairs_hook=unique)
    if args.command == "draft":
        return draft(plan, packet, args.apply)
    return match(plan, packet, args.mine)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Blueprint profile stopped: {exc}")
