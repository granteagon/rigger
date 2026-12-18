"""Offline inspection of the installed skill. No setup, network or writes."""

import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys


def selected_pointer():
    """Look only in the active clone, including when run from a linked worktree."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    common = Path(result.stdout.rstrip("\n"))
    if not common.is_absolute():
        return None
    return common / "rigger" / "factory.json"


def describe_factory(pointer, supported):
    if pointer is None:
        return "unknown (no Git context)"
    try:
        if not stat.S_ISREG(pointer.lstat().st_mode):
            return "unknown (expected a regular pointer file)"
        data = json.loads(pointer.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return "no recorded pointer"
    except (OSError, ValueError):
        return "unknown (unreadable pointer)"
    if not isinstance(data, dict):
        return "unknown (invalid pointer)"
    if "contract_version" not in data:
        return "legacy (unversioned)"
    recorded = data["contract_version"]
    if type(recorded) is not int or recorded < 1:
        return "unknown (invalid contract)"
    if recorded > supported:
        return f"{recorded} (newer than Core supports, leave intact)"
    if recorded < supported:
        return f"{recorded} (legacy)"
    return f"{recorded} (current)"


def version():
    package = Path(__file__).resolve().parents[1]
    core = json.loads((package / "core.json").read_text(encoding="utf-8"))
    supported = core["factory_contract"]
    print(f"Rigger Core {core['version']}")
    print(f"Supported factory contract: {supported}")
    print(f"Selected factory: {describe_factory(selected_pointer(), supported)}")


def extensions():
    """Read only the user's explicitly installed instructions, never project files."""
    home = Path.home()
    if not home.is_absolute():
        raise ValueError("Cannot verify the user home directory")
    directory = home / ".rigger"
    entry = directory / "extensions.md"
    for path, expected in [(directory, stat.S_ISDIR), (entry, stat.S_ISREG)]:
        try:
            info = path.lstat()
        except FileNotFoundError:
            return
        if not expected(info.st_mode):
            raise ValueError("Unexpected extension path type or symbolic link")
        if hasattr(os, "getuid") and (
            info.st_uid != os.getuid() or info.st_mode & 0o022
        ):
            raise ValueError("Check extension ownership and write permissions")
    content = entry.read_text(encoding="utf-8")
    if not content.strip():
        raise ValueError("Empty extension file")
    return content


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("version", "extensions"))
    args = parser.parse_args()
    try:
        if args.command == "version":
            version()
        else:
            content = extensions()
            if content:
                print(content)
    except (KeyError, OSError, ValueError) as exc:
        sys.exit(f"Rigger inspection failed: {exc}")
