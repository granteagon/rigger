"""Exercise installed commands using isolated homes and a simulated next GitHub release."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_releases import r


SOURCE = Path(__file__).resolve().parents[1] / "skills/rigger"


class InstalledCommands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / ".agents/skills/rigger"
        shutil.copytree(SOURCE, self.root)
        self.project = self.home / "checkout"
        self.env = {"HOME": str(self.home), "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1"}
        subprocess.run(["git", "init", "-q", self.project], env=self.env, check=True)

    def command(self, *args, script="maintenance.py", ok=True):
        result = subprocess.run([sys.executable, "-I", "-B", self.root / "scripts" / script, *args],
                                cwd=self.project, env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def test_factory_commands(self):
        state = self.project / ".git/rigger"
        self.command("upgrade", "--preview", ok=False)
        self.assertFalse(state.exists())
        folder = state / "skills/project"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("Original")
        (folder / "catalog.md").write_text("Catalog")
        (state / "data").mkdir()
        (state / "factory.json").write_text(json.dumps({
            "mode": "private", "data_root": "data", "delivery_skill": "skills/project/SKILL.md",
            "specialist_catalog": "skills/project/catalog.md"}))
        before = r.package_files(self.home)
        token = self.command("upgrade", "--preview").split()[-1]
        self.assertEqual(before, r.package_files(self.home))
        self.assertIn("Upgraded", self.command("upgrade", "--apply", token))
        self.assertIn("No changes", self.command("upgrade", "--preview"))
        self.assertIn("2 (current)", self.command("version", script="inspect_core.py"))
        self.command("upgrade", "--rollback")
        self.assertEqual("Original", (folder / "SKILL.md").read_text())
        self.assertEqual(r.package_files(self.root), r.package_files(SOURCE))

    def test_offline_commands_and_notice_preference(self):
        before = r.package_files(self.home)
        self.assertEqual("", self.command("notice"))
        self.assertEqual(before, r.package_files(self.home))
        self.command("notices", "on")
        self.assertTrue((self.home / ".rigger/notices.json").exists())
        self.command("notices", "off")
        self.assertEqual(before, r.package_files(self.home))
        self.command("upgrade", ok=False)
        self.command("update", "--source", "elsewhere", ok=False)
        self.assertFalse((self.project / ".git/rigger").exists())

    def test_installed_update_and_offline_rollback(self):
        # Only the release transport is substituted. Execute the installed CLI in
        # separate processes so rollback must work from the replaced installation.
        # Exercise a simulated stable-to-stable upgrade even on development builds.
        path = self.root / "core.json"
        manifest = json.loads(path.read_bytes())
        manifest["version"] = manifest["version"].split("-")[0]
        path.write_text(json.dumps(manifest))
        files = r.package_files(self.root)
        old_version = manifest["version"]
        target = ".".join(map(str, (*r.numbers(old_version)[:2], r.numbers(old_version)[2] + 1)))
        lock = self.home / ".agents/.skill-lock.json"
        lock.write_text(json.dumps({"version": 3, "skills": {"rigger": {
            "source": r.REPO, "sourceType": "github", "skillPath": "skills/rigger/SKILL.md",
            "skillFolderHash": r.git_hash(files), "commit": "a"*40}}}))
        ext = self.home / ".rigger/extensions.md"
        ext.parent.mkdir(mode=0o700)
        ext.write_text("Private weather command")
        ext.chmod(0o600)
        state = self.project / ".git/rigger/data/runs"
        state.mkdir(parents=True)
        (state / "checkpoint.md").write_text("waiting")
        before = r.package_files(state)
        harness = """
import json, sys
from pathlib import Path
root = Path.home()/".agents/skills/rigger"
sys.path.insert(0, str(root / "scripts"))
import maintenance, releases
files = releases.package_files(root)
next_version = sys.argv.pop(1)
candidate = dict(files)
candidate["core.json"] = json.dumps(dict(json.loads(files["core.json"]), version=next_version)).encode()
releases.latest = lambda: next_version
releases.release = lambda v: ("b"*40, candidate) if v == next_version else ("a"*40, files)
sys.exit(maintenance.main(root))
"""
        def run(*args):
            return subprocess.check_output([sys.executable, "-I", "-B", "-c", harness, target, *args],
                                           cwd=self.project, env=self.env, text=True)
        self.assertIn("Installed files match", run("check"))
        self.assertIn("update --apply " + "b"*40, run("update"))
        self.assertEqual(r.package_files(self.root), files)
        run("update", "--apply", "b"*40)
        self.assertIn(target, self.command("version", script="inspect_core.py"))
        self.assertEqual(ext.read_text(), self.command("extensions", script="inspect_core.py").strip())
        self.assertEqual(before, r.package_files(state))
        self.command("rollback")
        self.assertEqual(r.package_files(self.root), files)
        self.assertEqual(ext.read_text(), self.command("extensions", script="inspect_core.py").strip())
        self.assertEqual(before, r.package_files(state))
        self.assertEqual(json.loads(lock.read_text())["skills"]["rigger"]["commit"], "a"*40)
