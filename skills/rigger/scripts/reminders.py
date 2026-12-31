"""Offer personal prompt reminders. Only connect writes a client setting."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import stat
import subprocess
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
    var = {"codex": "CODEX_HOME", "claude": "CLAUDE_CONFIG_DIR"}.get(client)
    base = Path((var and os.environ.get(var)) or home / ("." + client))
    require(home in base.parents and ".." not in base.parts,
            "review client location")
    for parent in (base, *base.parents):
        require(not (parent / ".git").exists(), "project configuration needs manual review")
        if parent == home:
            break
    skill = (home / ".agents" if codex else base) / "skills/rigger"
    if client == "cursor" and not skill.exists() and not skill.is_symlink():
        skill = home / ".agents/skills/rigger"
    return skill, base / ("settings.json" if client == "claude" else "hooks.json")


def eligible(client):
    skill, path = locations(client)
    if client == "cursor" and not path.parent.is_dir():
        return False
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


def configured(client):
    if client == "codex":
        verify = ("Review Settings → Hooks → From Plugins → Rigger or /hooks "
                  "in the CLI. If you trust it, approve it and run $rigger activation probe")
    elif client == "cursor":
        verify = ("Select Project in one checkout. Ask for Rigger activation probe "
                  "in a fresh single-folder foreground chat. Only session start is supported.")
        return {"status": "configured", "verify": "Reminder delivery is unverified. " + verify}
    else:
        verify = "Review client trust and run /rigger activation probe"
    return {"status": "configured",
            "verify": f"Reminder delivery is unverified. {verify} in a fresh chat."}


def plugin_files():
    # Dot-prefixed archive components are rejected by every released updater.
    # Install the compatibility manifest at its Codex-specific path only here.
    bundle = ROOT / "codex-plugin"
    files = {}
    for name in ("plugin.json", "assets/mark.svg", "hooks/hooks.json"):
        path = bundle / name
        for part in {bundle, path.parent, path}:
            info = part.lstat()
            require(info.st_uid == os.getuid() and not info.st_mode & 0o022 and
                    (stat.S_ISREG(info.st_mode) if part == path else stat.S_ISDIR(info.st_mode)),
                    "unsafe plugin file")
        dest = ".codex-plugin/plugin.json" if name == "plugin.json" else name
        files[dest] = path.read_bytes()
    return files


def codex_plan(path, result, matches):
    """Offer only the bundled plugin. Never promote a project to a personal source."""
    catalog = Path.home() / ".agents/plugins/marketplace.json"
    raw, market = settings(catalog)
    if raw is None:
        market = {"name": "rigger-local", "interface": {"displayName": "Rigger Local"},
                  "plugins": []}
    name = market.get("name")
    plugins = market.get("plugins")
    require(isinstance(name, str) and re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]*", name)
            and isinstance(plugins, list) and all(isinstance(p, dict) for p in plugins),
            "review personal marketplace")
    source = path.parent / "plugins/rigger"
    for directory_path in (source.parent, source.parent / "cache", catalog.parent):
        if directory_path.is_symlink() or directory_path.exists():
            info = directory_path.lstat()
            require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
                    and not info.st_mode & 0o022, "review plugin directory")
    require(not (catalog.parent / ".git").exists(), "review personal marketplace location")
    entry = {"name": "rigger", "source": {"source": "local",
             "path": "./" + source.relative_to(Path.home()).as_posix()},
             "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
             "category": "Productivity"}
    existing = [p for p in plugins if p.get("name") == "rigger"]
    cache = path.parent / "plugins/cache"
    # A cache entry can survive disabling a plugin. Never register a second copy.
    cached = list(cache.glob("*/rigger/*/hooks/hooks.json"))
    if (cached or source.exists() or source.is_symlink() or (existing and existing != [entry])):
        if (not matches and existing == [entry] and len(cached) == 1
                and cached[0].parents[3].name == name and source.is_dir()
                and not source.is_symlink()):
            return {"status": "review", "known": True, "reason": (
                "Existing Rigger plugin. Review trust in /hooks and run $rigger activation probe. "
                "Delivery is unverified.")}, None, None
        return {"status": "review", "reason": (
            "Check Settings → Hooks → From Plugins → Rigger or /hooks in the CLI. "
            "Review any other Rigger entry before running $rigger activation probe. "
            "Delivery is unverified.")}, None, None
    if not existing:
        plugins.append(entry)
    files = plugin_files()
    hook = json.loads(files["hooks/hooks.json"])["hooks"][EVENT][0]
    exe = shutil.which("codex")
    if not exe or not Path(exe).is_absolute() or not Path("/usr/bin/python3").is_file():
        return {"status": "review", "reason": "Check Codex CLI and /usr/bin/python3 availability."}, None, None
    binary = Path(exe).resolve(strict=True)
    require(not any((folder / ".git").exists() for folder in binary.parents),
            "review project CLI outside automatic setup")
    require(binary.stat().st_uid in (0, os.getuid()) and not binary.stat().st_mode & 0o022,
            "review Codex CLI")
    result.update(marketplace=str(catalog), entry=entry, group=hook, source=str(source),
                  cli_revision=[binary.stat().st_ino, binary.stat().st_mtime_ns],
                  files={key: hashlib.sha256(value).hexdigest() for key, value in files.items()},
                  install=[str(binary), "plugin", "add", "rigger@" + name, "--json"],
                  config=str(path.parent / "config.toml"))
    if matches:
        result["remove"] = matches[0]
    return result, raw, market


def plan(client):
    require(eligible(client), "no matching personal installation")
    skill, path = locations(client)
    trusted_install(skill)
    raw, data = settings(path)
    event = "sessionStart" if client == "cursor" else EVENT
    if client == "cursor":
        require(data.setdefault("version", 1) == 1, "unsupported Cursor hooks")
    group = config(client, skill / "scripts/activation.py")["hooks"][event][0]
    groups = data.setdefault("hooks", {}).setdefault(event, [])
    require(isinstance(groups, list), "invalid prompt hooks")
    matches = []
    for existing in groups:
        require(isinstance(existing, dict), "invalid prompt group")
        hooks = [existing] if client == "cursor" else existing.get("hooks")
        require(isinstance(hooks, list), "invalid prompt group")
        for hook in hooks:
            require(isinstance(hook, dict) and hook.get("type", "command") == "command"
                    and isinstance(hook.get("command"), str) and hook["command"].strip(),
                    "review existing prompt hook")
            if "activation.py" in hook["command"]:
                matches.append(existing)
    result = {"file": str(path), "group": group, "event": event}
    if matches:
        if client == "cursor":
            # The first local trial used Apple's system launcher, which resolves
            # to the Xcode interpreter rather than preserving argv[0].
            standard = dict(group, command=shlex.join(["/usr/bin/python3", "-I", "-B",
                                str(skill / "scripts/activation.py"), "hook", "cursor"]))
            if matches == [standard]:
                return dict(result, group=standard, **configured(client)), raw, data
        require(matches == [group], "review existing activation hooks before connecting")
        if client != "codex":
            return dict(result, **configured(client)), raw, data
    market_raw = None
    if client == "codex":
        result, market_raw, market = codex_plan(path, result, matches)
        if "status" in result:
            return result, raw, data
        if matches:
            groups.remove(matches[0])
            if not groups:
                del data["hooks"][event]
        data = (data, market_raw, market)
    else:
        groups.append(group)
    refusal = choices(preferences(create=False, client=client)).get(client, "")
    approval = digest(json.dumps([client, result, raw, market_raw, version(),
                                  refusal if refusal.startswith("declined-") else None],
                                 sort_keys=True))
    return dict(result, status="offer", approval=approval), raw, data


def encoded(data):
    return (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def install_plugin(item, raw, data):
    """Retire only the approved legacy group, after verifying the installed hook."""
    target = Path(item["file"])
    hooks, previous, market = data
    catalog = Path(item["marketplace"])
    catalog.parent.mkdir(mode=0o700, exist_ok=True)
    require(settings(catalog)[0] == previous and settings(target)[0] == raw,
            "settings changed, preview again")
    changed = settings(catalog)[1] != market
    content = encoded(market)
    cache = target.parent / "plugins/cache" / market["name"] / "rigger"
    source = Path(item["source"])
    files = plugin_files()
    require(item["files"] == {k: hashlib.sha256(v).hexdigest() for k, v in files.items()},
            "plugin changed")
    source.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not source.parent.is_symlink(), "unsafe plugin location")
    source.mkdir(mode=0o700)
    try:
        for name, payload in files.items():
            dest = source / name
            dest.parent.mkdir(mode=0o700, exist_ok=True)
            atomic(dest, payload)
        require(settings(catalog)[0] == previous, "marketplace changed")
        if changed:
            atomic(catalog, content)
        result = subprocess.run(item["install"], cwd=Path.home(), stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=45, check=True)
        installed = json.loads(result.stdout)
        require(isinstance(installed, dict) and installed.get("pluginId") == item["install"][3]
                and isinstance(installed.get("installedPath"), str), "unexpected plugin")
        root = Path(installed["installedPath"])
        require(root.parent == cache.resolve() and root.name not in (".", "..")
                and not root.is_symlink()
                and settings(root / "hooks/hooks.json")[1].get("hooks") == {EVENT: [item["group"]]}
                and all((root / name).read_bytes() == payload for name, payload in files.items()),
                "check installed plugin")
        if "remove" in item:
            require(settings(target)[0] == raw, "review existing user hooks")
            atomic(target, encoded(hooks))
            require(settings(target)[1] == hooks, "verify user hook removal")
    except (subprocess.SubprocessError, *ERRORS):
        if not cache.exists() and not source.is_symlink():
            for name, payload in files.items():
                dest = source / name
                if (not dest.parent.is_symlink() and not dest.is_symlink()
                        and dest.is_file() and dest.read_bytes() == payload):
                    dest.unlink()
                    dest.parent.rmdir()
            source.rmdir()
        if changed and not cache.exists() and settings(catalog)[0] == content.decode():
            if previous is None:
                catalog.unlink()
            else:
                atomic(catalog, previous.encode())
        return {"status": "review", "reason": "Check the Rigger plugin and User config before retrying."}
    return configured("codex")


def preferences(create=True, client=None):
    base = Path.home()
    for name in (".rigger", "activation"):
        base = base / name
        if not create and not base.exists() and not base.is_symlink():
            return None
        directory(base, create)
    # Older versions reject unknown client keys on rollback.
    return base / ("cursor-reminders.json" if client == "cursor" else "reminders.json")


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
    with exclusive(preferences().parent, wait=True):
        current = version()
        result = {}
        for client in targets:
            path = preferences(client=client)
            saved = choices(path)
            if saved.get(client) == current or saved.get(client, "").startswith("declined-"):
                continue
            try:
                item, _, _ = plan(client)
                if item["status"] == "offer" or (item["status"] == "review" and not item.get("known")):
                    result[client] = item
            except ERRORS:
                result[client] = {"status": "review", "reason": "Check existing client settings."}
            saved[client] = current
            atomic(path, json.dumps(saved).encode())
        return result


def decide(client, approval=None):
    require(eligible(client), "no matching personal installation")
    path = preferences(client=client)
    with exclusive(path.parent, wait=True):
        saved = choices(path)
        if approval is None:
            saved[client] = "declined-" + secrets.token_hex(16)
            atomic(path, json.dumps(saved).encode())
            return {"status": "declined"}
        item, raw, data = plan(client)
        require(item.get("approval") == approval, "settings changed, preview again")
        saved[client] = version()
        if client == "codex":
            result = install_plugin(item, raw, data)
            if result["status"] == "configured":
                try:
                    atomic(path, json.dumps(saved).encode())
                except ERRORS:
                    return {"status": "review", "reason": "Plugin installed. Check reminder preferences."}
            return result
        target = Path(item["file"])
        content = encoded(data)
        target.parent.mkdir(mode=0o700, exist_ok=True)
        require(settings(target)[0] == raw, "settings changed, preview again")
        atomic(target, content)
        try:
            require(settings(target)[1] == data, "check saved client settings")
            atomic(path, json.dumps(saved).encode())
        except ERRORS:
            return {"status": "review", "reason": "Settings were written. Verify before retrying."}
        return configured(client)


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
