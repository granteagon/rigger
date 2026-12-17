import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_releases import install, package, r
import core_update as u


class UpdateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / ".agents/skills/rigger"
        self.old = package("0.1.0")
        self.new = package("0.2.0")
        for filename in ("maintenance", "releases", "core_update", "factory_upgrade"):
            self.new[f"scripts/{filename}.py"] = b"pass"
        self.new["references/maintenance.md"] = b"upgrade"
        self.oldsha = "a" * 40
        self.sha = "b" * 40
        self.mock = contextlib.ExitStack()
        self.addCleanup(self.mock.close)
        self.out = self.mock.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.mock.enter_context(patch.dict(os.environ, HOME=str(self.home), XDG_STATE_HOME=""))
        self.mock.enter_context(patch.object(r, "latest", return_value="0.2.0"))
        self.mock.enter_context(patch.object(r, "release", side_effect=lambda v:
            (self.oldsha, self.old) if v == "0.1.0" else (self.sha, self.new)))

    def managed(self):
        install(self.root, self.old)
        self.lock = u.lock_path(self.root)
        self.entry = dict(sourceType="github", source=r.REPO, skillPath="skills/rigger/SKILL.md",
                          **u.identity(self.root, self.oldsha, self.old))
        self.lock.write_text(json.dumps({"version": 3 if self.lock.name.startswith(".") else 2, "skills": {"rigger": self.entry, "other": {}}}))

    def assert_restored(self):
        self.assertEqual(r.package_files(self.root), self.old)
        self.assertEqual(u.lock_info(self.root)[1], self.entry)

    def test_global_preview_apply_rollback(self):
        self.managed()
        ext = self.home / ".rigger/extensions.md"
        ext.parent.mkdir()
        ext.write_text("My routes")
        run = self.home / "work/.git/rigger/data/runs/1/ledger.jsonl"
        run.parent.mkdir(parents=True)
        run.write_text("paused")
        specialist = self.root.parent / "other/SKILL.md"
        specialist.parent.mkdir()
        specialist.write_text("authorized")
        before = r.package_files(self.home)
        u.update(self.root)
        self.assertEqual(before, r.package_files(self.home))
        self.assertIn("--apply " + self.sha, self.out.getvalue())
        u.update(self.root, self.sha)
        self.assertEqual(r.package_files(self.root), self.new)
        self.assertEqual(u.lock_info(self.root)[1]["skillFolderHash"], r.git_hash(self.new))
        lock = json.loads(self.lock.read_text())
        lock["skills"]["other"]["new"] = True
        self.lock.write_text(json.dumps(lock))
        u.rollback(self.root)
        self.assert_restored()
        self.assertTrue(u.lock_info(self.root)[0]["skills"]["other"]["new"])
        self.assertEqual(ext.read_text(), "My routes")
        self.assertEqual(specialist.read_text(), "authorized")
        self.assertEqual(run.read_text(), "paused")
        self.assertRaises(ValueError, u.rollback, self.root)

    def test_shared_client_copies(self):
        self.managed()
        client = self.home / ".claude/skills/rigger"
        install(client, self.old)
        for flag in (dict(installMode="copy"), dict(subagents=["helper"])):
            self.lock.write_text(json.dumps({"version": 3, "skills": {"rigger": dict(self.entry, **flag)}}))
            for root in (self.root, client):
                with self.assertRaisesRegex(ValueError, "copy"):
                    u.update(root, self.sha)
                self.assertEqual(r.package_files(root), self.old)

    def test_project_lock(self):
        self.root = self.home / "project/.agents/skills/rigger"
        self.managed()
        u.update(self.root, self.sha)
        self.assertEqual(u.lock_info(self.root)[1]["computedHash"], u.computed_hash(self.new))
        u.rollback(self.root)
        self.assert_restored()

    def test_manual_and_edited_after_update(self):
        self.root = self.home / "custom/rigger"
        install(self.root, self.old)
        u.update(self.root, self.sha)
        self.assertEqual(r.package_files(self.root), self.new)
        extra = self.root / "extra"
        extra.write_text("later work")
        self.assertRaises(ValueError, u.rollback, self.root)
        self.assertEqual(extra.read_text(), "later work")
        extra.unlink()
        u.rollback(self.root)
        self.assertEqual(r.package_files(self.root), self.old)

    def test_rejects_wrong_revision_edits_and_unverified_source(self):
        self.managed()
        self.assertRaises(ValueError, u.update, self.root, "c"*40)
        self.assert_restored()
        (self.root / "local").touch()
        self.assertRaisesRegex(ValueError, "modifications", u.update, self.root, self.sha)
        (self.root / "local").unlink()
        for field, value in [("source", "fork/rigger"), ("commit", self.sha),
                             ("ref", "pinned"), ("skillFolderHash", "incorrect")]:
            self.lock.write_text(json.dumps({"skills": {"rigger": dict(self.entry, **{field: value})}}))
            self.assertRaises(ValueError, u.update, self.root, self.sha)
            self.assertEqual(r.package_files(self.root), self.old)
        self.assertFalse(u.state_dir(self.root).exists())

    def test_staging_failure_never_replaces_package(self):
        self.managed()
        self.new["scripts/broken.py"] = b"not python !"
        self.assertRaises(SyntaxError, u.update, self.root, self.sha)
        self.assert_restored()

    def test_lock_failure_reverts_switch(self):
        self.managed()
        real = u.set_entry
        def fail(root, before, after):
            if after["commit"] == self.sha:
                raise OSError("write failed")
            real(root, before, after)
        with patch.object(u, "set_entry", side_effect=fail):
            self.assertRaises(OSError, u.update, self.root, self.sha)
        self.assert_restored()

    def test_interrupted_switch_offline_recovery(self):
        self.managed()
        with patch.object(u, "set_entry", side_effect=KeyboardInterrupt):
            self.assertRaises(KeyboardInterrupt, u.update, self.root, self.sha)
        self.assertEqual(r.package_files(self.root), self.new)
        with patch.object(r, "release", side_effect=AssertionError):
            u.rollback(self.root)
        self.assert_restored()

    def test_tampered_backup_refused(self):
        self.managed()
        u.update(self.root, self.sha)
        state = u.state_dir(self.root)
        (state / u.record_at(state)["backup"] / "SKILL.md").write_text("tampered")
        self.assertRaises(ValueError, u.rollback, self.root)
        self.assertEqual(r.package_files(self.root), self.new)

    def test_xdg_v3_and_busy_installer(self):
        os.environ["XDG_STATE_HOME"] = str(self.home / "xdg")
        (self.home / "xdg/skills").mkdir(parents=True)
        self.managed()
        self.assertEqual(self.lock, self.home / "xdg/skills/.skill-lock.json")
        busy = self.lock.with_name(self.lock.name + ".lock")
        busy.touch()
        self.assertRaises(FileExistsError, u.update, self.root, self.sha)
        self.assertTrue(busy.exists())
        self.assert_restored()
        busy.unlink()
        u.update(self.root, self.sha)
        u.rollback(self.root)
        self.assert_restored()

    def test_missing_recovery_module(self):
        self.managed()
        del self.new["scripts/maintenance.py"]
        self.assertRaisesRegex(ValueError, "recovery", u.update, self.root, self.sha)
        self.assert_restored()

    def test_rollback_race_preserves_concurrent_work(self):
        self.managed()
        u.update(self.root, self.sha)
        real = u.swap
        def race(a, b):
            (a / "SKILL.md").write_text("concurrent edit")
            real(a, b)
        with patch.object(u, "swap", side_effect=race):
            self.assertRaisesRegex(ValueError, "concurrent", u.rollback, self.root)
        self.assertEqual((self.root / "SKILL.md").read_text(), "concurrent edit")

    def test_offline_helper_survives_interrupted_rollback(self):
        import subprocess
        import sys
        self.managed()
        u.update(self.root, self.sha)
        with patch.object(u, "set_entry", side_effect=KeyboardInterrupt):
            self.assertRaises(KeyboardInterrupt, u.rollback, self.root)
        script, = u.state_dir(self.root).glob("recover-*/rollback.py")
        subprocess.run([sys.executable, "-I", "-B", script], capture_output=True, check=True)
        self.assert_restored()
