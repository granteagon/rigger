"""Exercise the installed task helper with no Git, executable search path or network dependency."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class TaskTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.work = self.home / "shop"
        self.work.mkdir()
        package = self.home / "installed/rigger"
        shutil.copytree(Path(__file__).resolve().parents[1] / "skills/rigger", package)
        self.script = package / "scripts/task.py"
        self.root = self.home / ".rigger/tasks"
        self.brief = dict(workflow="Packing", task="Draft tomorrow’s packing list", sources=["orders.csv"])

    def call(self, *args, data="", ok=True):
        result = subprocess.run([sys.executable, "-I", "-B", self.script, *map(str, args)],
                                cwd=self.work, env={"HOME": str(self.home), "PATH": ""},
                                text=True, capture_output=True, input=data)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        if ok:
            return json.loads(result.stdout)
        self.assertFalse(result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def start(self):
        return self.call("start", data=json.dumps(self.brief))

    def test_shop_resume_review_and_learning(self):
        export = self.work / "orders.csv"
        export.write_text("id,paid,units\nA,yes,2\nB,no,1\n")
        original = export.read_bytes()
        first = self.start()
        key = first["run"]
        self.assertEqual(first["factory"]["id"], key.split("/")[0])
        self.assertEqual(first["next"], ["evidence"])
        self.call("save", key, 1, "evidence", data="orders.csv A paid x2, B unpaid x1")
        self.call("save", key, 2, "draft", data="Pack three")
        self.call("save", key, 3, "revise", data="B is unpaid")
        self.assertEqual(export.read_bytes(), original)
        self.assertEqual(list(self.work.iterdir()), [export])
        self.work = self.home
        folder = self.root / key
        before = {p: p.stat().st_mtime_ns for p in folder.iterdir()}
        resumed = self.call("resume", key)
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in folder.iterdir()})
        self.assertEqual(resumed["index"], 4)
        self.assertEqual(resumed["next"], ["draft"])
        self.assertEqual(resumed["history"][0]["content"]["sources"], ["orders.csv"])
        self.call("save", key, 4, "draft", data="Pack two from A. Hold B.")
        self.call("save", key, 5, "reviewed", data="A + B reconciled. No shipments.")
        last = self.call("save", key, 6, "learning", data="Propose checking payment first.")
        self.assertEqual(last["next"], [])
        self.call("save", key, 7, "draft", data="replace", ok=False)
        history = self.call("resume", key)["history"]
        self.assertEqual(history[2]["content"], "Pack three")
        self.assertEqual(history[4]["content"], "Pack two from A. Hold B.")
        self.assertEqual(history[-1]["content"], "Propose checking payment first.")
        self.assertEqual(list(self.root.parent.iterdir()), [self.root])
        for p in self.root.rglob("*"):
            self.assertFalse(p.stat().st_mode & 0o077)

    def test_legacy_garden_resumes_and_reuses_only_selected_workflow(self):
        shop = self.start()
        self.brief = dict(workflow="Basil care", task="Recommend morning care",
                          sources=["weather 7am", "basil guide"])
        garden = self.start()
        key = garden["run"]
        self.assertNotEqual(shop["factory"]["id"], garden["factory"]["id"])
        # Existing multi-source runs from before bind used plain evidence.
        prior = self.root / key / "00000001.json"
        prior.write_text(json.dumps(dict(run=key, step="evidence", content="7am moisture 24%, rain 80%.")))
        prior.chmod(0o600)
        original = prior.read_bytes()
        self.assertEqual(self.call("resume", key)["next"], ["draft"])
        self.call("save", key, 2, "draft", data="Wait and recheck after rain.")
        self.call("save", key, 3, "reviewed", data="Both references checked. No actuation.")
        self.call("save", key, 4, "learning", data="Check forecast age before use.")
        self.assertEqual(len(self.call("resume", key)["history"]), 5)
        self.assertEqual(prior.read_bytes(), original)
        following = self.call("start", garden["factory"]["id"],
                              data=json.dumps(dict(task="Check again", sources=["noon reading"])))
        self.assertEqual(following["factory"], garden["factory"])
        self.assertNotEqual(following["run"], key)
        self.assertEqual(len(self.call("resume", following["run"])["history"]), 1)
        self.assertEqual(len(self.call("resume", shop["run"])["history"]), 1)

    def test_invalid_selection_and_input_never_initialize(self):
        for key in ("../outside", "a"*16 + "/" + "b"*16):
            self.call("resume", key, ok=False)
        for brief in ("{}", "broken", json.dumps(dict(self.brief, sources=[]))):
            self.call("start", data=brief, ok=False)
        self.assertFalse(self.root.parent.exists())

    def test_wrong_step_writer_and_damaged_history(self):
        key = self.start()["run"]
        self.call("save", key, 1, "reviewed", data="skip", ok=False)
        self.call("save", key, 1, "evidence", data=" ", ok=False)
        self.call("save", key, 1, "evidence", data="original")
        self.call("save", key, 1, "evidence", data="overwrite", ok=False)
        self.assertEqual(self.call("resume", key)["history"][1]["content"], "original")
        (self.root / key / "00000000.json").unlink()
        self.call("resume", key, ok=False)

    def test_linked_or_exposed_state_fails_closed(self):
        self.root.parent.symlink_to(self.work)
        self.call("start", data=json.dumps(self.brief), ok=False)
        self.assertFalse(list(self.work.iterdir()))
        self.root.parent.unlink()
        key = self.start()["run"]
        brief = self.root / key / "00000000.json"
        brief.chmod(0o644)
        self.call("resume", key, ok=False)
        brief.rename(self.work / "brief")
        brief.symlink_to(self.work / "brief")
        self.call("resume", key, ok=False)
