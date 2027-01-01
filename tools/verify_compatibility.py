"""Exercise released packages from a clean clone. No network or live installations."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RELEASES = {
    "0.1.0": "c33eaf193ab37e0ad541cb4a6c2f5fd1898a8b3c",
    "0.2.0": "9a04514611d59bc73fd2e6c1699f1887311780b1",
    "0.3.0": "f27872236376f7f7a1c167410aa42e2d4bbfb4d9",
    "0.4.0": "c59d3ee8c0a664357cc1c761c996a7b77eaba37c",
    "0.5.0": "f0ebf70698a1f07a379c4d670b4d6ab555c335bc",
    "1.1.0": "1741a042c937095b2dc67b5de461d008cc071fdc",
    "1.0.0": "4f0c4dfba20b66cb19b0523ad5f6c6eb118c54a3",
    "1.2.0": "e71f5466529741b5ce9d1d152061181d052594c4",
    "1.3.0": "43b7237413b33890cefa7dc9578613d722a91257",
    "1.4.0": "e422a90710ff325165bc4c383dd9ee26fafc7421",
    "1.4.1": "896e9c8dc03844089ee69c63b410afe9347e9375",
    "1.5.0": "318e7f5f17b16b33f850bed4eb7d3809a0a4950f",
    "1.5.1": "03cc75b7232f9523121e589c99acc33ba1e9385e",
    "1.6.0": "9cdcc8c70c63f175337663253c58752695aa4b48",
    "1.7.0": "1a5b333916fb2b7d5bedc5f0c172e09f11baf67a",
}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args])


def revision(name):
    return git("rev-parse", name).decode().strip()


def cli(root, script, *args, data=None):
    raw = data if isinstance(data, str) else json.dumps(data)
    return subprocess.check_output([sys.executable, "-I", "-B", root / "scripts" / (script + ".py"),
                                    *args], input=raw, text=True, cwd=Path.home())


def plugin_override(root, space):
    edit = {"workflow": "pack", "setting": "binding", "role": "review", "value": "kit:review"}
    args = ("tune", "edit", space)
    preview = json.loads(cli(root, *args, data=edit))
    cli(root, *args, "--approve", preview["digest"], data=edit)
    return json.loads(cli(root, "workspace", "structure", space))


def trial(old_version):
    # This entry point is invoked only in a disposable child with a fresh module cache.
    home = Path.cwd()
    check(Path.home().resolve() == home and (home / ".trial").is_file(), "expected disposable home")
    root = home / ".agents/skills/rigger"
    tag = "v" + old_version
    before = revision(tag + "^{commit}")
    check(before == RELEASES[old_version], "tag identity changed")
    with zipfile.ZipFile(io.BytesIO(git("archive", "--format=zip", before, "skills/rigger"))) as z:
        z.extractall(home / "archive")
    shutil.copytree(home / "archive/skills/rigger", root)
    target = ROOT / "skills/rigger"
    new_version = json.loads((target / "core.json").read_bytes())["version"]
    ext = home / ".rigger/extensions.md"
    ext.parent.mkdir(mode=0o700)
    ext.write_text("Use private review for the synthetic project.")
    ext.chmod(0o600)
    check(old_version in cli(root, "inspect_core", "version"), "wrong starting version")
    if old_version == "1.3.0":
        spec = {"name": "Shop", "factories": {"shop": {"owner": "Owner"}},
                "workflows": {"pack": {"factory": "shop", "purpose": "Prepare orders",
                                       "specialists": ["review"]}},
                "specialists": {"review": "reader"}}
        space = json.loads(cli(root, "workspace", "create", data=spec))["workspace"]
        cli(root, "workspace", "structure", space)
    paused = None
    if (root / "scripts/task.py").is_file():
        paused = json.loads(cli(root, "task", "start", data={
            "task": "Review order A", "sources": ["supplied order"], "workflow": "packing"}))["run"]
    if old_version == "0.1.0":
        # 0.1 predates automatic updates. Keep its complete original tree for recovery.
        backup = home / "manual-backup"
        root.rename(backup)
        shutil.copytree(target, root)
        check(new_version in cli(root, "inspect_core", "version"), "manual replacement failed")
        check(ext.read_text() in cli(root, "inspect_core", "extensions"), "extension unavailable")
        root.rename(home / "manual-candidate")
        backup.rename(root)
    else:
        sys.path.insert(0, str(root / "scripts"))
        import core_update as updater
        import releases as releases
        sha = revision("HEAD")
        old, new = releases.package_files(root), releases.package_files(target)
        check(releases.git_hash(old) == revision(tag + ":skills/rigger"), "old tree mismatch")
        check(releases.git_hash(new) == revision("HEAD:skills/rigger"), "uncommitted package")
        entry = dict(sourceType="github", source=releases.REPO, skillPath="skills/rigger/SKILL.md",
                     **updater.identity(root, before, old))
        lock = updater.lock_path(root)
        lock.write_text(json.dumps({"version": 3, "skills": {"other": {}, "rigger": entry}}))
        registry = {old_version: (before, old), new_version: (sha, new)}
        if old_version in ("1.5.1", "1.6.0"):
            hooks = home / ".codex/hooks.json"
            hooks.parent.mkdir()
            legacy = cli(root, "activation", "config", "codex")
            hooks.write_text(legacy)
            (home / ".cursor").mkdir()
        # Simulate only the remote registry. The starting tag supplies the actual updater.
        with patch.object(releases, "latest", return_value=new_version), \
                patch.object(releases, "release", side_effect=registry.__getitem__), \
                contextlib.redirect_stdout(io.StringIO()):
            snapshot = releases.package_files(home)
            updater.update(root)
            check(snapshot == releases.package_files(home), "preview mutated state")
            updater.update(root, sha)
        check(releases.package_files(root) == new, "package drift")
        check(updater.lock_info(root)[1]["commit"] == sha, "wrong installer identity")
        check(ext.read_text() in cli(root, "inspect_core", "extensions"), "extension unavailable")
        if paused:
            resumed = json.loads(cli(root, "task", "resume", paused))
            check(resumed["next"] == ["evidence"], "lost paused task")
            cli(root, "task", "save", paused, "1", "evidence", data="Order A verified")
        if old_version == "1.3.0":
            edited = plugin_override(root, space)
            workflow = edited["definition"]["workflows"]["pack"]
            check(workflow["bindings"]["review"] == "kit:review", "plugin override lost")
        if old_version in ("1.5.1", "1.6.0"):
            check(hooks.read_text() == legacy, "changed hooks without approval")
            check((root / "codex-plugin/plugin.json").is_file(), "missing branded plugin")
            preview = json.loads(cli(root, "reminders", "preview", "cursor"))
            check(preview["event"] == "sessionStart", "missing Cursor offer")
        cli(root, "maintenance", "rollback")
        check(releases.package_files(root) == old, "rollback drift")
        if old_version == "1.3.0":
            # The old reader must fail closed. A compatible reader can still recover the edit.
            result = subprocess.run([sys.executable, "-I", "-B", root / "scripts/workspace.py",
                                     "structure", space], text=True, capture_output=True)
            check(result.returncode == 1 and not result.stdout and "invalid local binding" in result.stderr,
                  "unexpected legacy handling of a plugin override")
            check(json.loads(cli(target, "workspace", "structure", space)) == edited,
                  "plugin override changed during rollback")
        check(json.loads(lock.read_bytes())["skills"] == {"other": {}, "rigger": entry}, "lock drift")
        if paused:
            resumed = json.loads(cli(root, "task", "resume", paused))
            check(resumed["history"][-1]["content"] == "Order A verified", "lost newer evidence")
    check(old_version in cli(root, "inspect_core", "version"), "wrong restored version")
    check(ext.read_text() == "Use private review for the synthetic project.", "extension changed")
    print(f"PASS {tag} -> {new_version} -> {tag}", "with paused task" if paused else "")


def main():
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder).resolve()
        clone = base / "clean"
        env = {"HOME": str(base), "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_CONFIG_GLOBAL": os.devnull}
        subprocess.run(["git", "clone", "-q", "--no-local", str(ROOT), str(clone)], check=True, env=env)
        check(revision("HEAD") == subprocess.check_output(
            ["git", "-C", clone, "rev-parse", "HEAD"], text=True, env=env).strip(), "wrong clone revision")
        print("Candidate", revision("HEAD"), "package", revision("HEAD:skills/rigger"), flush=True)
        for version in RELEASES:
            home = base / version
            home.mkdir(mode=0o700)
            (home / ".trial").touch()
            subprocess.run([sys.executable, "-I", "-B", clone / "tools" / Path(__file__).name, version],
                           check=True, cwd=home, env=dict(env, HOME=str(home)))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main()
    elif len(sys.argv) == 2 and sys.argv[1] in RELEASES:
        trial(sys.argv[1])
    else:
        sys.exit("Run without arguments from a complete clone with release tags.")
