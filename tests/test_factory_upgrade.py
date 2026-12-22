import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_releases import install, package, r
import factory_upgrade as f


class FactoryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name).resolve()
        self.root = self.temp / "rigger"
        install(self.root, package("0.2.0"))
        self.project = self.temp / "project"
        subprocess.run(["git", "init", "-q", self.project], check=True)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.project)
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.stack.enter_context(patch.dict(os.environ, HOME=str(self.temp)))
        self.state = self.project / ".git/rigger"
        self.pointer = self.state / "factory.json"
        self.ledger = self.state / "data/runs/123/ledger.jsonl"
        self.ledger.parent.mkdir(parents=True)
        self.ledger.write_text("waiting")
        self.factory = f.Factory(self.root)

    def setup_factory(self, mode="private", version=2):
        folder = "skills/delivery" if mode == "private" else ".agents/skills/delivery"
        base = self.state if mode == "private" else self.project
        self.entry = base / folder / "SKILL.md"
        self.catalog = self.entry.with_name("catalog.md")
        self.entry.parent.mkdir(parents=True)
        self.entry.write_bytes(b"# Local delivery\r\nKeep all approvals.\r\n")
        self.catalog.write_text("Specialist bindings")
        self.info = dict(mode=mode, delivery_skill=folder + "/SKILL.md",
                         specialist_catalog=folder + "/catalog.md", data_root="data",
                         outreach_skill={"anchor": "state", "path": "skills/outreach/SKILL.md"},
                         legacy_data_roots=[{"anchor": "state", "path": "old-data"}])
        if version:
            self.info["contract_version"] = version
        self.pointer.write_text(json.dumps(self.info))
        self.before = [self.entry.read_bytes(), self.pointer.read_bytes()]

    def apply(self):
        self.factory.apply(f.fingerprint(self.factory.plan()))

    def restored(self):
        self.assertEqual(self.before, [self.entry.read_bytes(), self.pointer.read_bytes()])

    def test_private_preview_legacy_apply_and_undo(self):
        self.setup_factory(version=None)
        before = r.package_files(self.temp)
        with contextlib.redirect_stdout(io.StringIO()) as preview:
            self.factory.preview()
        self.assertIn("core_version", preview.getvalue())
        self.assertIn("delivery SKILL.md", preview.getvalue())
        self.assertEqual(before, r.package_files(self.temp))
        self.assertFalse(self.factory.directory.exists())
        self.apply()
        self.assertIn(self.before[0], self.entry.read_bytes())
        info = json.loads(self.pointer.read_text())
        self.assertEqual(info["contract_version"], 2)
        self.assertEqual(info["delivery_skill"]["anchor"], "state")
        for key in ("legacy_data_roots", "outreach_skill"):
            self.assertEqual(info[key], self.info[key])
        snapshot = r.package_files(self.temp)
        self.apply()
        self.assertEqual(snapshot, r.package_files(self.temp))
        self.catalog.write_text("New binding")
        self.ledger.write_text("resumed")
        later = self.state / "data/decisions.md"
        later.write_text("approved and proposed")
        self.factory.rollback()
        self.restored()
        self.assertEqual(self.catalog.read_text(), "New binding")
        self.assertEqual(self.ledger.read_text(), "resumed")
        self.assertEqual(later.read_text(), "approved and proposed")
        self.assertRaises(ValueError, self.factory.rollback)

    def test_existing_factory_retains_decision_ownership(self):
        self.setup_factory(version=None)
        record = self.state / "data/decisions.md"
        record.write_text("Local-only outcome. Original wording survives.")
        self.catalog.write_text("[Writer](../writer/SKILL.md) reads data/decisions.md")
        self.entry.write_text("Local intro\n" + f.LEGACY_BLOCK + "Local footer")
        before = r.package_files(self.temp)
        one = self.factory.plan()
        self.assertEqual(one, self.factory.plan())
        self.assertEqual(r.package_files(self.temp), before)
        self.apply()
        updated = self.entry.read_text()
        self.assertIn("each deliverable", updated)
        self.assertIn("Local footer", updated)
        self.assertEqual(updated.count(f.BEGIN), 1)
        self.assertNotIn("Local-only", updated)
        self.assertEqual(record.read_text(), "Local-only outcome. Original wording survives.")
        self.assertEqual(self.factory.plan()["before"], self.factory.plan()["after"])
        self.assertFalse((self.temp / ".rigger/workspaces").exists())

    def test_team_and_subsequent_edit(self):
        self.setup_factory("team")
        (self.state / "data/private.md").write_text("PRIVATE-OWNER-CORRECTION")
        self.apply()
        self.assertIn("direct specialist call", self.entry.read_text())
        for item in (self.catalog, self.entry):
            self.assertNotIn("PRIVATE-OWNER-CORRECTION", item.read_text())
        info = json.loads(self.pointer.read_text())
        self.assertEqual(info["delivery_skill"]["anchor"], "checkout")
        self.assertEqual(info["data_root"]["anchor"], "state")
        self.assertNotIn(str(self.temp), self.entry.read_text())
        self.entry.write_text("later edit")
        self.assertRaisesRegex(ValueError, "later edits", self.factory.rollback)
        self.assertEqual(self.entry.read_text(), "later edit")
        self.assertEqual(json.loads(self.pointer.read_text()), info)

    def test_future_and_unsafe_paths(self):
        self.setup_factory(version=3)
        self.assertRaisesRegex(ValueError, "unsupported", self.factory.preview)
        for path in ("../outside", "/etc/passwd", "data/SKILL.md"):
            self.pointer.write_text(json.dumps(dict(self.info, contract_version=1, delivery_skill=path)))
            self.assertRaises(ValueError, self.factory.preview)
        self.assertFalse(self.factory.directory.exists())
        self.assertEqual(self.entry.read_bytes(), self.before[0])

    def test_conflicts_and_stale_preview(self):
        self.setup_factory()
        token = f.fingerprint(self.factory.plan())
        self.catalog.write_text("changed")
        self.assertRaisesRegex(ValueError, "stale", self.factory.apply, token)
        self.restored()
        self.entry.write_text(f.BEGIN + "customized" + f.END)
        self.assertRaisesRegex(ValueError, "edited", self.factory.preview)
        self.assertFalse(self.factory.directory.exists())

    def race(self, operation):
        swap = f.swap
        saved = False
        def edit(path, staged):
            nonlocal saved
            if path == self.entry and not saved:
                saved = True
                path.write_text("owner save")
            swap(path, staged)
        with patch.object(f, "swap", side_effect=edit):
            self.assertRaises(ValueError, operation)
        self.assertEqual(self.entry.read_text(), "owner save")
        self.assertEqual(self.ledger.read_text(), "waiting")

    def test_save_during_apply(self):
        self.setup_factory()
        self.race(self.apply)

    def test_save_during_rollback(self):
        self.setup_factory("team")
        self.apply()
        self.race(self.factory.rollback)

    def test_interruption_recovered_without_consuming_checkpoint(self):
        self.setup_factory()
        replace = f.replace_checked
        def crash(path, expected, content):
            if path == self.pointer:
                raise KeyboardInterrupt
            replace(path, expected, content)
        with patch.object(f, "replace_checked", side_effect=crash):
            self.assertRaises(KeyboardInterrupt, self.apply)
        self.assertIn(f.BEGIN, self.entry.read_text())
        self.assertRaisesRegex(ValueError, "incomplete", self.factory.preview)
        f.Factory(self.root).rollback()
        self.restored()
        self.assertEqual(self.ledger.read_text(), "waiting")

    def test_write_error_restores_before_image(self):
        self.setup_factory("team", 1)
        replace = f.replace_checked
        def fail(path, expected, content):
            if path == self.pointer:
                raise OSError("disk full")
            replace(path, expected, content)
        with patch.object(f, "replace_checked", side_effect=fail):
            self.assertRaises(OSError, self.apply)
        self.restored()

    def test_missing_pointer_and_missing_catalog_do_not_create_files(self):
        self.assertRaises(ValueError, self.factory.preview)
        self.setup_factory()
        self.catalog.unlink()
        self.assertRaises(ValueError, self.factory.preview)
        self.assertFalse(self.factory.directory.exists())
        self.restored()

    def test_core_cannot_be_delivery_and_team_mode_is_retained(self):
        self.setup_factory("team")
        for folder in (".agents/skills/rigger", "skills/rigger"):
            entry = self.project / folder / "SKILL.md"
            entry.parent.mkdir(parents=True)
            entry.write_text("Core")
            self.pointer.write_text(json.dumps(dict(self.info, delivery_skill=folder+"/SKILL.md")))
            self.assertRaisesRegex(ValueError, "Core", self.factory.preview)
            self.assertEqual(entry.read_text(), "Core")
        self.pointer.write_text(json.dumps(self.info))
        self.entry.chmod(0o644)
        self.apply()
        self.assertEqual(self.entry.stat().st_mode & 0o777, 0o644)
        self.factory.rollback()
        self.assertEqual(self.entry.stat().st_mode & 0o777, 0o644)
