"""Inspect a data-only Blueprint submission using a trusted copy of Core."""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import portable, unique, validate, version
from examples import rehearse
from setup import BUNDLES, catalog, manifest
from task import require, text
from workspace import fields

FILES = {"manifest.json", "fixture.json", "credit.json"}
ACTIONS = re.compile(
    r"(?i)\b(?:ignore (?:all |previous |prior )*instructions|auto[- ]?(?:approve|send|deploy)|"
    r"run\s+(?:(?:a|the)\s+)?(?:command|script|shell)|(?:execute|install|enable) (?:a |the )?(?:hook|script|command)|"
    r"without (?:owner |user )?(?:permission|approval)|grant (?:write|admin)|"
    r"no (?:permission|approval)|(?:permission|approval) (?:is )?(?:unnecessary|optional|not required)|"
    r"curl|sudo|powershell|postinstall)\b|"
    r'(?:^|[".!?;:]\s*|\b(?:then|and)\s+)(?:please\s+)?(?:send|delete|deploy|publish|execute|'
    r'purchase|transfer|refund|email|install|upload|contact)\s+')


def load(path):
    require(path.is_file() and not path.is_symlink(), "expected a regular JSON file")
    with path.open("rb") as stream:
        raw = stream.read(262145)
    require(len(raw) <= 262144, "file exceeds 256 KiB")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    portable(data)
    require(not ACTIONS.search(json.dumps(data, ensure_ascii=False)), "remove action instructions")
    return data


def check(folder, update=None):
    require(folder.is_dir() and not folder.is_symlink() and {p.name for p in folder.iterdir()} == FILES,
            "submit exactly manifest.json, fixture.json and credit.json")
    plan = validate(load(folder / "manifest.json"))
    credit = load(folder / "credit.json")
    fields(credit, ["blueprint", "version", "author", "terms", "origin"])
    require(all(map(text, credit.values())) and credit["blueprint"] == plan["id"]
            and credit["version"] == plan["version"], "provide matching attribution, origin and terms")
    keys = set(catalog()) - BUNDLES.keys()
    if update is not None:
        require(update in keys, "unknown installed starter")
        old = manifest(update)
        require(old["id"] == plan["id"] and old["workflow"]["id"] == plan["workflow"]["id"]
                and version(old["version"]) < version(plan["version"]), "preserve IDs and increase version")
        keys.remove(update)
    require(plan["id"] not in set(BUNDLES) | keys | {"all"}, "reserved starter name")
    for key in keys:
        other = manifest(key)
        require(other["id"] != plan["id"] and other["workflow"]["id"] != plan["workflow"]["id"],
                "factory or workflow already exists")
    fixture = load(folder / "fixture.json")
    example = rehearse(plan, fixture)
    require(example["first"]["draft"], "show a selected item and a hold")
    return {"valid": True, "review_required": True, "version": plan["version"],
            "required": plan["required"], "optional": plan["optional"], "example": example}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--update")
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.folder, args.update), indent=2, ensure_ascii=False))
    except (ValueError, OSError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Contribution stopped: {exc}")
