"""Verified replacement of the running package. No factory discovery or edits."""
from contextlib import contextmanager
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

import releases as r
from releases import require


def computed_hash(files):
    """Skills CLI v2 project content hash for release files."""
    digest = hashlib.sha256()
    for name, data in sorted(files.items()):
        if b"\0" not in data:
            data = data.replace(b"\r\n", b"\n")
        digest.update(name.encode() + b"\0" + str(len(data)).encode() + b"\0" + data)
    return digest.hexdigest()


def lock_path(root):
    if root.parent.name != "skills" or root.parent.parent.name != ".agents":
        return None
    base = root.parent.parent
    if base != Path.home() / ".agents":
        return base.parent / "skills-lock.json"
    xdg = os.environ.get("XDG_STATE_HOME")
    if xdg:
        require(Path(xdg).is_absolute(), "XDG state path must be absolute")
        return Path(xdg) / "skills/.skill-lock.json"
    return base / ".skill-lock.json"


def lock_info(root):
    path = lock_path(root)
    if path is None:
        return None, None
    require(not path.is_symlink(), "linked installer lock")
    if not path.exists():
        return None, None
    require(path.is_file(), "invalid installer lock")
    data = json.loads(path.read_bytes())
    require(isinstance(data, dict) and isinstance(data.get("skills"), dict), "invalid installer lock")
    if "rigger" not in data["skills"]:
        return data, None
    entry = data["skills"]["rigger"]
    require(isinstance(entry, dict), "invalid Rigger lock entry")
    return data, entry


def identity(root, sha, files):
    if lock_path(root).name == ".skill-lock.json":
        return {"commit": sha, "skillFolderHash": r.git_hash(files)}
    return {"commit": sha, "computedHash": computed_hash(files)}


def verified_entry(root, sha, files):
    if root.parent.name == "skills" and root.parent.parent.name != ".agents":
        canonical = root.parent.parent.parent / ".agents/skills/rigger"
        require(lock_info(canonical)[1] is None, "noncanonical client copy, review manually")
    data, entry = lock_info(root)
    if entry is None:
        if root.parent.parent == Path.home() / ".agents" and os.environ.get("XDG_STATE_HOME"):
            fallback = root.parent.parent / ".skill-lock.json"
            require(not fallback.exists(), "ambiguous global installer location")
        return None
    schema = 2 if lock_path(root).name == "skills-lock.json" else 3
    require(data.get("version") == schema, "unsupported installer lock version")
    require(entry.get("installMode") in (None, "symlink") and "subagents" not in entry,
            "shared copy installation, review all clients manually")
    require(entry.get("sourceType") == "github" and entry.get("source") == r.REPO
            and entry.get("skillPath") == "skills/rigger/SKILL.md"
            and entry.get("sourceUrl") in (None, f"https://github.com/{r.REPO}.git",
                                           f"https://github.com/{r.REPO}")
            and not entry.get("ref") and not entry.get("skillName"),
            "unsupported, pinned or noncanonical installer source")
    require(all(entry.get(k) == v for k, v in identity(root, sha, files).items()),
            "installer record disagrees with verified release")
    return entry


def set_entry(root, expected, desired):
    if expected == desired:
        require(lock_info(root)[1] == expected, "installer record changed")
        return
    path = lock_path(root)
    require(path is not None, "installer location changed")
    # Match the skills CLI's exclusive-create mutex for the read-modify-write.
    mutex = path.with_name(path.name + ".lock")
    with mutex.open("xb"):
        try:
            data, entry = lock_info(root)
            require(entry == expected, "installer record changed during update")
            data["skills"]["rigger"] = desired
            r.atomic(path, (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())
        finally:
            mutex.unlink(missing_ok=True)


def swap(a, b):
    """Single namespace operation. Refuse a non-atomic delete/copy fallback."""
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        result = libc.renamex_np(os.fsencode(a), os.fsencode(b), 2)  # RENAME_SWAP
    elif sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, os.fsencode(a), -100, os.fsencode(b), 2)  # RENAME_EXCHANGE
    else:
        raise ValueError("atomic directory exchange unavailable on this platform")
    if result != 0:
        raise OSError(ctypes.get_errno(), "atomic package exchange failed")


@contextmanager
def exclusive(folder, *, wait=False):
    import fcntl
    fd = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def state_dir(root):
    key = hashlib.sha256(os.fsencode(root.resolve())).hexdigest()
    return Path.home() / ".rigger" / "updates" / key


def storage(root):
    path = state_dir(root)
    for p in (path.parent.parent, path.parent, path):
        r.private_dir(p)
    return path


def validate(files, version):
    if r.numbers(version) >= (0, 2, 0):
        required = {"scripts/maintenance.py", "scripts/releases.py", "scripts/core_update.py",
                    "scripts/factory_upgrade.py", "references/maintenance.md"}
        require(required <= files.keys(), "release lacks recovery support")
    require(r.REQUIRED <= files.keys() and r.manifest(files["core.json"])["version"] == version,
            "incomplete package or wrong version")
    require(b"\nname: rigger\n" in files["SKILL.md"], "invalid skill identity")
    for name, data in files.items():
        if name.endswith(".py"):
            compile(data, name, "exec")


def save_record(folder, record):
    r.atomic(folder / "transaction.json", json.dumps(record, indent=2).encode())


def record_at(folder):
    path = folder / "transaction.json"
    require(not path.is_symlink(), "unexpected linked transaction")
    return json.loads(path.read_bytes()) if path.exists() else None


def stage(root, files):
    tmp = Path(tempfile.mkdtemp(prefix=".rigger-stage-", dir=root.parent))
    try:
        for name, data in files.items():
            path = tmp / name
            require(not Path(name).is_absolute() and ".." not in Path(name).parts, "unsafe package path")
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(data)
        require(not r.compare(tmp, files), "staging verification failed")
        return tmp
    except BaseException:
        shutil.rmtree(tmp)
        raise


def recovery_copy(folder, root, backup):
    # This must still run if a rollback replaces Core with a pre-updater release.
    tools = folder / ("recover-" + backup.name)
    tools.mkdir(mode=0o700)
    for name in ("releases.py", "core_update.py"):
        shutil.copyfile(Path(__file__).with_name(name), tools / name)
    script = tools / "rollback.py"
    script.write_text("import sys\nfrom pathlib import Path\n"
                      "sys.path.insert(0, str(Path(__file__).resolve().parent))\n"
                      "from core_update import rollback\n"
                      f"rollback(Path({str(root)!r}))\n")
    print(f"Offline recovery helper: {script}", flush=True)


def exchange(root, tmp, expected):
    """Put an unexpectedly modified outgoing directory back before returning."""
    swap(root, tmp)
    try:
        require(r.git_hash(r.package_files(tmp)) == expected, "concurrent change during exchange")
    except BaseException:
        swap(root, tmp)
        raise


def restore(root, folder, record):
    require(record and record["status"] in ("switching", "installed", "restoring"),
            "no active Core backup")
    require(record["lock"] == str(lock_path(root)), "installer location changed")
    old = record["before"]
    new = record["after"]
    backup = folder / record["backup"]
    require(backup.parent == folder and backup.name.startswith("previous-"), "invalid backup name")
    files = r.package_files(backup)
    require(r.git_hash(files) == old["tree"], "backup does not match recorded package")
    validate(files, old["version"])
    current = r.git_hash(r.package_files(root))
    _, entry = lock_info(root)
    if record["status"] == "installed":
        require(current == new["tree"] and entry == new["entry"],
                "local files or installer record changed since update")
    require(current in (old["tree"], new["tree"]) and entry in (old["entry"], new["entry"]),
            "cannot reconcile unexpected package or installer changes")
    save_record(folder, dict(record, status="restoring"))
    if current != old["tree"]:
        tmp = stage(root, files)
        try:
            require(r.git_hash(r.package_files(root)) == current, "Core changed during rollback")
            exchange(root, tmp, current)
        finally:
            if r.git_hash(r.package_files(tmp)) in (current, old["tree"]):
                shutil.rmtree(tmp)
    set_entry(root, entry, old["entry"])
    require(not r.compare(root, files), "restored package failed verification")
    save_record(folder, dict(record, status="restored"))
    print("Restored Core", old["version"], "without changing factories or personal extensions.")


def rollback(root):
    folder = storage(root)
    with exclusive(folder):
        restore(root, folder, record_at(folder))


def update(root, apply=None):
    require(root.name == "rigger" and not root.is_symlink(), "select a canonical rigger installation")
    require(not (root.parent.name == "skills" and (root.parent.parent / ".git").exists()),
            "use the release process in a source checkout")
    require(not any(p.is_symlink() for p in (root.parent, root.parent.parent)), "linked installation")
    local = r.manifest((root / "core.json").read_bytes())["version"]
    stable = r.latest()
    print(f"Source: https://github.com/{r.REPO}/releases/tag/v{stable}")
    print(f"Core {local} → {stable}. Factory migration is separate.")
    sha, old = r.release(local)
    changes = r.compare(root, old)
    require(not changes, "local modifications: " + ", ".join(changes))
    entry = verified_entry(root, sha, old)
    print("Skills CLI installation" if entry else "Manual installation")
    if r.numbers(stable) <= r.numbers(local):
        print("No newer stable release.")
        return
    target, new = r.release(stable)
    validate(new, stable)
    require(r.manifest(new["core.json"])["factory_contract"] >= r.manifest(old["core.json"])["factory_contract"],
            "target drops factory contract support")
    print("Files:", ", ".join(sorted(k for k in new.keys() | old.keys() if old.get(k) != new.get(k))))
    if apply is None:
        print(f"Review the release, then run $rigger update --apply {target}")
        return
    require(apply == target, "release changed since preview, check again")
    after = dict(entry, **identity(root, target, new)) if entry else None
    folder = storage(root)
    with exclusive(folder):
        prior = record_at(folder)
        require(not prior or prior["status"] in ("installed", "restored"),
                "interrupted transaction, run $rigger rollback first")
        require(not r.compare(root, old) and lock_info(root)[1] == entry, "installation changed")
        record = {"status": "switching", "lock": str(lock_path(root)),
                  "before": {"version": local, "tree": r.git_hash(old), "entry": entry},
                  "after": {"version": stable, "tree": r.git_hash(new), "entry": after}}
        tmp = stage(root, new)
        try:
            backup = Path(tempfile.mkdtemp(dir=folder, prefix="previous-"))
            record["backup"] = backup.name
            shutil.copytree(root, backup, symlinks=True, dirs_exist_ok=True)
            require(not r.compare(backup, old) and not r.compare(root, old), "backup verification failed")
            recovery_copy(folder, root, backup)
            save_record(folder, record)
            require(record_at(folder) == record, "update journal verification failed")
            try:
                exchange(root, tmp, record["before"]["tree"])
                require(not r.compare(root, new), "installed package differs from staged release")
                set_entry(root, entry, after)
                require(lock_info(root)[1] == after, "installer verification failed")
                save_record(folder, dict(record, status="installed"))
            except Exception:
                restore(root, folder, record)
                raise
        finally:
            if r.git_hash(r.package_files(tmp)) in (record["before"]["tree"], record["after"]["tree"]):
                shutil.rmtree(tmp)
    print(f"Installed Core {stable}. Restart the agent. Backup: {backup}")
    return True
