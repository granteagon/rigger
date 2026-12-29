"""Offer personal prompt reminders. Only connect writes a client setting."""
import argparse
import json
import os
from pathlib import Path
import secrets
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from activation import CLIENTS, EVENT, config, digest
from core_update import exclusive
from releases import atomic
from task import directory, read, require

ERRORS = (OSError, ValueError, RuntimeError, ImportError, RecursionError)


def locations(client):
    home = Path.home()
    require(os.name == "posix" and home.is_absolute(), "personal reminders require POSIX")
    codex = client == "codex"
    app = ".codex" if codex else ".claude"
    var = "CODEX_HOME" if codex else "CLAUDE_CONFIG_DIR"
    base = Path(os.environ.get(var) or home / app)
    require(home in base.parents and ".." not in base.parts,
            "review client location")
    for parent in (base, *base.parents):
        require(not (parent / ".git").exists(), "project configuration needs manual review")
        if parent == home:
            break
    skill = (home / ".agents" if codex else base) / "skills/rigger"
    return skill, base / ("hooks.json" if codex else "settings.json")


def eligible(client):
    skill, _ = locations(client)
    # Personal Claude links to the shared .agents copy are common. Never
    # register an account hook pointing at a project or an arbitrary checkout.
    return (ROOT in (Path.home() / ".agents/skills/rigger", skill)
            and skill.resolve() == ROOT and (ROOT / "scripts/activation.py").is_file()
            and not (ROOT / "scripts/activation.py").is_symlink())


def trusted_install(skill):
    home = Path.home()
    for path in (skill, ROOT):
        for parent in path.parents:
            info = parent.lstat()
            require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
                    and not info.st_mode & 0o022, "unsafe installation directory")
            if parent == home:
                break
    if skill != ROOT:
        require(skill.is_symlink() and skill.lstat().st_uid == os.getuid()
                and Path(os.path.normpath(skill.parent / os.readlink(skill))) == ROOT,
                "unexpected skill link")
    scripts = ROOT / "scripts"
    for file in (ROOT, scripts, *scripts.rglob("*")):
        info = file.lstat()
        require(info.st_uid == os.getuid() and not info.st_mode & 0o022
                and (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)),
                "unsafe reminder installation")


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate setting")
    return data


def settings(path):
    for parent in reversed(path.parents):
        if parent == Path.home() or Path.home() in parent.parents:
            if parent == path.parent and not parent.exists() and not parent.is_symlink():
                break
            info = parent.lstat()
            require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
                    and not info.st_mode & 0o022, "unsafe client directory")
    if not path.exists() and not path.is_symlink():
        return None, {}
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            and info.st_nlink == 1 and not info.st_mode & 0o022, "unsafe client settings")
    raw = path.read_bytes().decode("utf-8")
    data = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(data, dict) and isinstance(data.get("hooks", {}), dict),
            "invalid client settings")
    return raw, data


def plan(client):
    require(eligible(client), "no matching personal installation")
    skill, path = locations(client)
    trusted_install(skill)
    raw, data = settings(path)
    group = config(client, skill / "scripts/activation.py")["hooks"][EVENT][0]
    groups = data.setdefault("hooks", {}).setdefault(EVENT, [])
    require(isinstance(groups, list), "invalid prompt hooks")
    matches = []
    for existing in groups:
        require(isinstance(existing, dict) and isinstance(existing.get("hooks"), list),
                "invalid prompt group")
        for hook in existing["hooks"]:
            require(isinstance(hook, dict) and hook.get("type") == "command"
                    and isinstance(hook.get("command"), str) and hook["command"].strip(),
                    "review existing prompt hook")
            if "activation.py" in str(hook.get("command", "")):
                matches.append(existing)
    result = {"file": str(path), "group": group}
    if matches:
        require(matches == [group], "review existing activation hooks before connecting")
        return dict(result, status="configured"), raw, data
    groups.append(group)
    refusal = choices(preferences(create=False)).get(client, "")
    approval = digest(json.dumps([client, result, raw, version(),
                                  refusal if refusal.startswith("declined-") else None],
                                 sort_keys=True))
    return dict(result, status="offer", approval=approval), raw, data


def preferences(create=True):
    base = Path.home()
    for name in (".rigger", "activation"):
        base = base / name
        if not create and not base.exists() and not base.is_symlink():
            return None
        directory(base, create)
    return base / "reminders.json"


def choices(path):
    if path is None or (not path.exists() and not path.is_symlink()):
        return {}
    saved = read(path)
    require(isinstance(saved, dict) and all(k in CLIENTS and isinstance(v, str)
                                           for k, v in saved.items()), "invalid reminder choices")
    return saved


def version():
    data = json.loads((ROOT / "core.json").read_text(encoding="utf-8"))
    require(isinstance(data, dict) and isinstance(data.get("version"), str), "invalid version")
    return data["version"]


def offer():
    """Reserve each offer once, even if two clients start at the same time."""
    targets = []
    for client in CLIENTS:
        try:
            if eligible(client):
                targets.append(client)
        except ERRORS:
            continue
    if not targets:
        return {}
    path = preferences()
    with exclusive(path.parent, wait=True):
        prior = choices(path)
        saved = prior.copy()
        current = version()
        result = {}
        for client in targets:
            if saved.get(client) == current or saved.get(client, "").startswith("declined-"):
                continue
            try:
                item, _, _ = plan(client)
                if item["status"] == "offer":
                    result[client] = item
            except ERRORS:
                result[client] = {"status": "review", "reason": "Check existing client settings."}
            saved[client] = current
        if saved != prior:
            atomic(path, json.dumps(saved).encode())
        return result


def decide(client, approval=None):
    require(eligible(client), "no matching personal installation")
    path = preferences()
    with exclusive(path.parent, wait=True):
        saved = choices(path)
        if approval is None:
            saved[client] = "declined-" + secrets.token_hex(16)
            atomic(path, json.dumps(saved).encode())
            return {"status": "declined"}
        item, raw, data = plan(client)
        require(item.get("approval") == approval, "settings changed, preview again")
        saved[client] = version()
        target = Path(item["file"])
        content = (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
        target.parent.mkdir(mode=0o700, exist_ok=True)
        require(settings(target)[0] == raw, "settings changed, preview again")
        atomic(target, content)
        try:
            require(settings(target)[1] == data, "check saved client settings")
            atomic(path, json.dumps(saved).encode())
        except ERRORS:
            return {"status": "review", "reason": "Settings were written. Verify before retrying."}
        return {"status": "configured", "verify": "Review client trust and probe in a fresh chat."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("offer")
    for action in ("preview", "decline", "connect"):
        command = sub.add_parser(action)
        command.add_argument("client", choices=CLIENTS)
        if action == "connect":
            command.add_argument("approval")
    args = parser.parse_args()
    try:
        if args.action == "offer":
            return offer()
        if args.action == "preview":
            return plan(args.client)[0]
        return decide(args.client, getattr(args, "approval", None))
    except ERRORS:
        parser.error("Could not verify reminder setup. Check the installation and client settings.")


if __name__ == "__main__":
    print(json.dumps(main()))
