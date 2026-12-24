"""Validate and compose private workflow templates. No execution or discovery."""
import argparse
import base64
import binascii
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from task import require, text
from workspace import bindings, configure, current, fields, identifier, layout, mapping, space_path, strings

CORE = json.loads((Path(__file__).resolve().parents[1] / "core.json").read_bytes())
VERSION = re.compile(r"(?:0|[1-9]\d{0,5})(?:\.(?:0|[1-9]\d{0,5})){2}", re.ASCII)
# Reject material that does not belong in portable, public examples. Never echo it.
UNSAFE = re.compile(
    r"(?i)(?:[/\\`$<>]|(?:^|\s)~|\.{2}|\S+@\S+|[a-z0-9_-]{40,}|"
    r"\b(?:gh[pousr]_|github_pat_|sk-|xox[baprs]-|AKIA|ASIA)[a-z0-9_-]{8,}|"
    r"\b(?:sk|rk|pk)_(?:live|test)_[a-z0-9]{8,}|\bbasic\s+[a-z0-9+]{6,}={1,2}|"
    r"\b(?:AIza[a-z0-9_-]{35}|whsec_[a-z0-9_-]{16,})|"
    r"(?:authorization|proxy-authorization)\s*[:=]\s*\S+|"
    r"-----BEGIN|\bbearer\s+\S+|(?:secret|password|passwd|api[ _-]?key|token|credential)"
    r"[\s\x22']*[:=]|\b(?:https?|file|ssh|data):|[\x00-\x1f\x7f])")


FORBIDDEN = {"shell", "exec", "execute", "command", "postinstall", "installer",
             "hook", "hooks", "webhook", "deploy", "admin", "sudo", "write", "send",
             "sh", "bash", "zsh", "dash", "fish", "powershell", "pwsh", "cmd", "python",
             "python3", "node", "npm", "npx", "pip", "curl", "wget", "install", "preinstall"}


def valid_capability(value):
    return (identifier(value) and not FORBIDDEN.intersection(re.split("[-_]", value))
            and re.sub("[-_]", "", value) not in FORBIDDEN)


def valid_provider(value):
    # A plugin-qualified local binding is never a portable capability ID.
    return (text(value) and not UNSAFE.search(value) and value.count(":") <= 1
            and all(valid_capability(part) for part in value.split(":")))


def version(value):
    require(text(value) and VERSION.fullmatch(value), "expected a stable major.minor.patch version")
    return tuple(map(int, value.split(".")))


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


def unique(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "duplicate JSON key")
        result[name] = value
    return result


def basic_credentials(value):
    # Unpadded Basic authentication includes a colon after decoding. Avoid
    # rejecting ordinary instructions such as "check the basic requirements".
    for candidate in re.findall(r"(?i)\bbasic\s+([a-z0-9+]{4,})", value):
        try:
            if b":" in base64.b64decode(candidate + "=" * (-len(candidate) % 4), validate=True):
                return True
        except (ValueError, binascii.Error):
            continue
    return False


def portable(value):
    if isinstance(value, dict):
        for key, item in value.items():
            portable(key)
            portable(item)
    elif isinstance(value, list):
        for item in value:
            portable(item)
    elif isinstance(value, str):
        require(text(value) and len(value) <= 500 and not UNSAFE.search(value) and not basic_credentials(value),
                "remove secrets, paths, links or unsafe text before importing")


def validate(plan, *, compatible=True):
    fields(plan, ["schema", "id", "version", "core", "contract", "visibility", "required",
                  "optional", "sources", "workflow", "learning", "examples", "verification"], ["activities"])
    portable(plan)
    require(type(plan["schema"]) is int and plan["schema"] == 1, "unsupported Blueprint schema")
    require(identifier(plan["id"]) and plan["visibility"] == "private", "invalid identity or visibility")
    version(plan["version"])
    fields(plan["core"], ["min", "before"])
    installed = version(CORE["version"].split("-")[0])
    lower, upper = version(plan["core"]["min"]), version(plan["core"]["before"])
    require(lower < upper and (not compatible or lower <= installed < upper), "incompatible Core version")
    require(type(plan["contract"]) is int and plan["contract"] > 0 and
            (not compatible or plan["contract"] == CORE["factory_contract"]), "incompatible factory contract")
    for name in ("required", "optional"):
        require(strings(plan[name]) and all(map(valid_capability, plan[name])), "invalid capability IDs")
    require(not set(plan["required"]).intersection(plan["optional"]), "ambiguous capability")
    if "activities" in plan:
        require(lower >= (1, 4, 0), "activities need Core 1.4.0 or later")
        roles = set(plan["required"] + plan["optional"])
        activities = mapping(plan["activities"])
        require(activities, "expected at least one activity")
        for trigger in activities.values():
            fields(trigger, ["when", "roles"])
            require(text(trigger["when"]) and strings(trigger["roles"]) and trigger["roles"]
                    and set(trigger["roles"]) <= roles, "expected declared activity roles")
    require(all(map(text, mapping(plan["sources"]).values())), "invalid source placeholder")
    fields(plan["workflow"], ["id", "purpose"])
    require(identifier(plan["workflow"]["id"]) and text(plan["workflow"]["purpose"]),
            "invalid workflow")
    require(text(plan["learning"]) and all(strings(plan[k]) and plan[k] for k in ("examples", "verification")),
            "provide learning, examples and verification")
    return plan


def activity_roles(plan, names):
    activities = plan.get("activities", {})
    require(strings(names) and set(names) <= activities.keys(), "unknown or repeated activity")
    return list(dict.fromkeys(role for name in names for role in activities[name]["roles"]))


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def compose(packet, space):
    fields(packet, ["blueprints"], ["skills", "connections"])
    require(isinstance(packet["blueprints"], list) and packet["blueprints"], "provide at least one Blueprint")
    plans = [validate(item) for item in packet["blueprints"]]
    skills = mapping(packet.get("skills", {}))
    connections = packet.get("connections", [])
    require(all(map(valid_provider, skills.values())) and strings(connections) and all(map(identifier, connections)),
            "inventory must contain only approved local IDs")
    portable([skills, connections])
    if space:
        revision, original = current(space_path(space))
    else:
        revision, original = 0, {"name": "Private workflows", "factories": {}, "workflows": {}}
    spec = deepcopy(original)
    roles = spec.setdefault("specialists", {})
    imports = spec.setdefault("blueprints", {})
    report = {"workspace": space, "revision": revision, "plans": [], "conflicts": [],
              "missing_connections": [], "missing_required": [], "missing_optional": [],
              "reused": {}, "preserved": [], "activations": []}
    seen = set()
    readers = {}
    placeholders = {}
    requested = {plan["id"] for plan in plans}
    for key, existing in imports.items():
        if key not in requested:
            placeholders.update(existing["manifest"]["sources"])
    for plan in plans:
        key = plan["id"]
        name = plan["workflow"]["id"]
        prior = imports.get(key)
        report["plans"].append({"id": key, "from": prior["manifest"]["version"] if prior else None,
                                "to": plan["version"], "workflow": name,
                                "purpose": plan["workflow"]["purpose"], "sources": plan["sources"],
                                "verification": plan["verification"], "visibility": plan["visibility"]})
        if "activities" in plan:
            report["plans"][-1]["activities"] = plan["activities"]
        if key in seen:
            report["conflicts"].append("duplicate Blueprint: " + key)
            continue
        seen.add(key)
        if prior:
            old = prior["manifest"]
            require(version(plan["version"]) >= version(old["version"]), "Blueprint downgrade refused")
            require(plan == old or plan["version"] != old["version"], "changed contents need a new version")
            require(old["workflow"]["id"] == name, "workflow identity changed")
        elif key in spec["factories"] or name in spec["workflows"]:
            report["conflicts"].append("factory or workflow already owned: " + key + "/" + name)
            continue
        for source, question in plan["sources"].items():
            if placeholders.setdefault(source, question) != question:
                report["conflicts"].append("inconsistent source: " + source)
            if source not in connections:
                report["missing_connections"].append(source)
        matched = []
        for kind in ("required", "optional"):
            for capability in plan[kind]:
                if capability in roles and capability in skills and roles[capability] != skills[capability]:
                    report["conflicts"].append("different specialist: " + capability)
                if capability in skills:
                    roles.setdefault(capability, skills[capability])
                if capability in roles:
                    matched.append(capability)
        generated = {"factory": key, "purpose": plan["workflow"]["purpose"], "specialists": matched}
        if not prior:
            spec["factories"][key] = {"owner": "Local owner"}
            spec["workflows"][name] = generated
        else:
            # Three-way comparison. Keep extra local fields and local deletions.
            local = spec["workflows"][name]
            for field, value in generated.items():
                baseline = prior["generated"][field]
                if local.get(field) == baseline:
                    local[field] = value
                elif local.get(field) != value:
                    report["preserved"].append(name + "." + field)
                    if value != baseline:
                        report["conflicts"].append("local and upstream changed: " + name + "." + field)
        # A locally removed role must stay removed even if it is still in the catalog.
        flow = spec["workflows"][name]
        effective = bindings(spec, flow)
        selected = {}
        for kind in ("required", "optional"):
            for role in plan[kind]:
                if role not in effective:
                    report["missing_" + kind].append(role)
                    continue
                selected[role] = effective[role]
                readers.setdefault(role, set()).add(effective[role])
                if role in flow.get("bindings", {}):
                    report["preserved"].append(name + ".bindings." + role)
        preview = report["plans"][-1]
        if flow["purpose"] != preview["purpose"]:
            preview["starter_purpose"] = preview["purpose"]
        preview.update(purpose=flow["purpose"], specialists=flow.get("specialists", []), bindings=selected)
        imports[key] = {"manifest": plan, "generated": deepcopy(generated)}
    # Never present one workflow's local override as the choice for every workflow.
    report["reused"] = {role: next(iter(values)) for role, values in readers.items() if len(values) == 1}
    for field in ("missing_connections", "missing_required", "missing_optional", "conflicts"):
        report[field] = sorted(set(report[field]))
    if not report["conflicts"]:
        layout(spec)
    report["changed"] = spec != original
    report["ready"] = not (report["conflicts"] or report["missing_connections"] or report["missing_required"])
    if report["ready"] and report["changed"]:
        report["digest"] = fingerprint([space, revision, original, packet, spec, CORE])
    return report, spec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    sub.add_parser("preview").add_argument("--space")
    apply = sub.add_parser("apply")
    apply.add_argument("digest")
    apply.add_argument("--space")
    args = parser.parse_args()
    raw = sys.stdin.buffer.read(262145)
    require(len(raw) <= 262144, "Blueprint input too large")
    packet = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if args.command == "validate":
        item = validate(packet)
        return {"valid": True, "id": item["id"], "version": item["version"]}
    report, spec = compose(packet, args.space)
    if args.command == "preview":
        return report
    require(report.get("digest") == args.digest, "blocked, unchanged or stale preview")
    target = SimpleNamespace(command="revise" if args.space else "create",
                             space=args.space, revision=report["revision"])
    return configure(target, spec, importing=True)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Blueprint stopped: {exc}")
