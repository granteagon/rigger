"""Inspect a data-only Blueprint submission using a trusted copy of Core."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import load, validate, version
from examples import rehearse
from maturity import packet
from setup import BUNDLES, catalog, manifest
from task import require, text
from workspace import fields

FILES = {"manifest.json", "fixture.json", "credit.json"}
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
    return {"review": packet(dict(manifest=plan, fixture=fixture, credit=credit)),
            "valid": True, "review_required": True, "version": plan["version"],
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
