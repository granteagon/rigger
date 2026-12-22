"""Read-only project advice. The host handles conversation, fit and public research."""
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bindings import assess
from blueprint import unique, valid_capability
from exchange import LIMIT, use
from inventory import available
from setup import choice, preview
from task import require, text
from workspace import fields, git, identifier, mapping, strings

SCOPES = ("personal", "repository")


def skill_names(root, layouts, warnings):
    """Inspect entry names only, one level deep in known layouts. Skip links."""
    names = set()
    for layout in layouts:
        folder = root
        try:
            for part in layout.split("/"):
                folder = folder / part
                if folder.is_symlink() or not folder.is_dir():
                    break
            else:
                for child in folder.iterdir():
                    if not identifier(child.name) or child.is_symlink() or not child.is_dir():
                        continue
                    skill = child / "SKILL.md"
                    if not skill.is_symlink() and skill.is_file():
                        names.add(child.name)
        except OSError:
            warnings.append("Incomplete skill inventory for " + layout)
    return sorted(names - {"rigger"})


def shortlist(outcome, catalog):
    """Surface explainable leads, never select a template from the project name."""
    def terms(value):
        return set(re.findall(r"[^\W_]{4,}", value.casefold())) - {
            "with", "from", "into", "that", "this", "have", "want", "make", "first", "draft", "review"}

    wanted = terms(outcome)
    leads = []
    for origin in ("bundled", "local"):
        for name, plan in catalog[origin].items():
            flow = plan["workflow"]
            words = terms(" ".join([name, flow["id"], flow["purpose"]]))
            matched = wanted & (words | {word + "s" for word in words})
            if len(matched) >= 2 or (matched and terms(name) <= matched):
                leads.append({"origin": origin, "name": name, "matched": sorted(matched)})
    return sorted(leads, key=lambda row: -len(row["matched"]))[:3]


def discover(scope, outcome):
    warnings, skills = [], {}
    layouts = [".agents/skills", ".codex/skills"]
    if "personal" in scope:
        home = Path.home()
        require(home.is_absolute(), "expected absolute home")
        skills["personal"] = skill_names(home, layouts, warnings)
    if "repository" in scope:
        try:
            root = Path(git(Path.cwd(), "--show-toplevel")).resolve()
            skills["repository"] = skill_names(root, layouts + ["skills"], warnings)
        except (OSError, subprocess.CalledProcessError):
            warnings.append("Current repository unavailable")
    catalog = available(warnings)
    return {"stage": "discover", "blueprints": catalog, "skills": skills,
            "shortlist": shortlist(outcome, catalog), "warnings": warnings}


def evaluate(selection, inventory):
    if "local" in selection:
        fields(selection, ["local"], ["space"])
        require("space" not in selection or text(selection["space"]), "expected workspace ID")
        report = use(selection["local"], selection.get("space"), inventory, None)
        handoff = dict(selection, inventory=inventory)
        report.pop("diff")
    else:
        report, _ = preview(choice(selection), inventory, None)
        handoff = dict(inventory, choice=selection)
    # Advice is never the approval surface. Re-preview the selected packet there.
    report.pop("digest", None)
    return report, handoff


def recommend(packet):
    selection = packet["choice"]
    require(isinstance(selection, dict), "expected a setup choice")
    candidates = {}
    for scope in SCOPES:
        for role, name in mapping(packet.get(scope, {})).items():
            require(valid_capability(name), "expected a verified skill ID")
            candidates.setdefault(role, {})[scope] = name
    # Even identical IDs may refer to different skills in two locations.
    choose = {role: names for role, names in candidates.items() if len(names) > 1}
    matches = {role: next(iter(names.values())) for role, names in candidates.items() if role not in choose}
    inventory = {}
    if matches:
        inventory["skills"] = matches
    if "connections" in packet:
        inventory["connections"] = packet["connections"]
    report, handoff = evaluate(selection, inventory)
    roles = set(report.get("missing_required", []) + report["missing_optional"])
    disciplines = mapping(packet.get("disciplines", {}))
    tools = mapping(packet.get("tools", {}))
    structure, sources = {}, {}
    for plan in report["plans"]:
        for key in ("required", "optional", "bindings"):
            roles.update(plan.get(key, ()))
        factory = plan["id"]
        structure[factory] = {"workflow": plan["workflow"],
                              "suggested_discipline": disciplines.get(factory)}
        for source in plan["sources"]:
            tool = tools.get(source, {"status": "unknown"})
            fields(tool, ["status"], ["name"])
            status = tool["status"]
            require(status in ("available", "missing", "unknown") and
                    ("name" not in tool or identifier(tool["name"])), "invalid tool observation")
            if report.get("conflicts"):
                step = "Resolve the layout conflict before verifying sources."
            elif source not in report["missing_connections"]:
                step = "Use the supplied material." if "outcome" in selection else "Use the verified source."
            elif status == "available":
                step = "Verify access or supply an export."
            else:
                step = "Request an export or a sample."
            sources[source] = dict(tool, next=step)
    require(candidates.keys() <= roles, "skill outside the selected roles")
    require(disciplines.keys() <= structure.keys() and all(map(identifier, disciplines.values())),
            "expected disciplines for selected factories only")
    require(tools.keys() <= sources.keys() and set(inventory.get("connections", [])) <= sources.keys(),
            "unknown source")
    research = assess(packet["research"]) if "research" in packet else None
    return {"stage": "recommend", "structure": structure, "sources": sources, "choose": choose,
            "research": research,
            "preview": report, "handoff": handoff}


def advise(packet):
    fields(packet, [], ["goal", "outcome", "confirmed", "scope", "choice", "personal",
                        "repository", "connections", "tools", "disciplines", "research"])
    for key in ("goal", "outcome"):
        if key in packet:
            require(text(packet[key]) and len(packet[key]) <= 500, "expected a short project brief")
    confirmed = packet.get("confirmed", False)
    require(type(confirmed) is bool, "expected confirmation status")
    scope = packet.get("scope", [])
    require(strings(scope) and set(scope) <= set(SCOPES), "unknown inventory scope")
    if "goal" not in packet:
        return {"stage": "clarify", "question": "What are you starting, and who is it for?"}
    if "outcome" not in packet:
        return {"stage": "clarify", "question": "What would you like to have in hand first?"}
    if not confirmed:
        return {"stage": "confirm", "question": f"For “{packet['goal']}”, should we start with “{packet['outcome']}”?"}
    if "choice" not in packet:
        return discover(scope, packet["outcome"])
    return recommend(packet)


if __name__ == "__main__":
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        require(len(raw) <= LIMIT, "project brief too large")
        print(json.dumps(advise(json.loads(raw.decode(), object_pairs_hook=unique))))
    except (OSError, ValueError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Project advice stopped: {exc}")
