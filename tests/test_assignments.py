"""Manual assignment journeys across separately installed CLI processes."""
from concurrent.futures import ThreadPoolExecutor
import json
import signal
import subprocess
import sys

from test_workspace import WorkspaceCase


class ManualWakeTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.create(self.simple)
        self.assignment = (self.space, "daily-orders")
        self.item = (*self.assignment, "order-17")
        self.call("create", *self.assignment, "pack", script="assignment")

    def wake(self, brief=None, ok=True):
        return self.call("wake", *self.item, script="assignment",
                         data=self.brief if brief is None else brief, ok=ok)

    def status(self):
        return self.call("status", *self.item, script="assignment")

    def crash_before_publication(self, filename):
        # Intercept only the selected atomic publication inside the child process.
        # All previous writes use the real installed helper and filesystem.
        driver = """
import os, runpy, signal, sys
from pathlib import Path
filename, script, *args = sys.argv[1:]
original = os.link
def crash_at_link(src, dst, *args, **kwargs):
    if Path(dst).name == filename:
        os.kill(os.getpid(), signal.SIGKILL)
    return original(src, dst, *args, **kwargs)
os.link = crash_at_link
sys.argv = [script, *args]
runpy.run_path(script, run_name='__main__')
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-c", driver, filename,
                                 self.pkg / "scripts/assignment.py", "wake", *self.item],
                                input=json.dumps(self.brief), cwd=self.home, env=self.env,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)

    def test_crash_after_child_before_receipt(self):
        self.assertEqual(self.status()["status"], "unseen")
        self.assertEqual(list((self.base / "runs").iterdir()), [])
        self.crash_before_publication("receipt.json")
        child, = (self.base / "runs").iterdir()
        header = json.loads((child / "00000000.json").read_bytes())
        self.assertEqual(header["content"], self.brief)
        self.assertEqual(self.call("resume", header["run"])["next"], ["evidence"])
        pending = self.status()
        self.assertEqual(pending["status"], "pending")
        self.assertEqual(pending["work"], "order-17")
        self.assertTrue(pending["reason"])
        self.assertEqual(pending["run"], header["run"])
        self.assertFalse(list(self.base.rglob("receipt.json")))

        self.assertIn("different", self.wake(dict(self.brief, sources=["other"]), ok=False))
        self.assertEqual(self.status(), pending)
        self.call("save", header["run"], 1, "evidence", data="Verified before replay")
        result = self.wake()
        self.assertEqual(self.call("resume", header["run"])["history"][1]["content"],
                         "Verified before replay")
        self.assertEqual(result["status"], "confirmed")
        self.assertEqual(result["operation"], pending["operation"])
        self.assertEqual(result["run"], header["run"])
        self.assertEqual(self.status(), result)
        self.assertEqual(self.wake(), result)
        self.assertEqual(list((self.base / "runs").iterdir()), [child])

    def test_concurrent_delivery_and_changed_inputs(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda _: self.wake(), range(6)))
        self.assertTrue(all(row == results[0] for row in results))
        self.assertEqual(results[0]["status"], "confirmed")
        self.assertIn("different", self.wake(dict(self.brief, task="Changed task"), ok=False))
        self.assertEqual(self.status(), results[0])
        self.assertEqual(len(list((self.base / "runs").iterdir())), 1)

    def test_crash_before_child_header(self):
        self.crash_before_publication("00000000.json")
        child, = (self.base / "runs").iterdir()
        self.assertFalse((child / "00000000.json").exists())
        pending = self.status()
        self.assertEqual(pending["status"], "pending")
        result = self.wake()
        self.assertEqual(result["status"], "confirmed")
        self.assertEqual(result["run"], self.space + "/" + child.name)
        self.assertEqual(self.call("resume", result["run"])["history"][0]["content"], self.brief)

    def test_assignment_keeps_selected_workflow_and_owner(self):
        self.call("create", self.space, "other", "unknown", script="assignment", ok=False)
        self.simple["factories"]["shop"]["owner"] = "Another owner"
        self.call("revise", self.space, 1, data=self.simple)
        self.call("status", *self.item, script="assignment", ok=False)
        self.wake(ok=False)
        self.assertFalse(list((self.base / "runs").iterdir()))

    def test_partial_header_with_unreadable_content_is_held(self):
        self.crash_before_publication("00000000.json")
        child, = (self.base / "runs").iterdir()
        header = child / "00000000.json"
        header.write_bytes(b"{")
        header.chmod(0o600)
        self.assertIn("reconcile", self.wake(ok=False))
        self.assertEqual(header.read_bytes(), b"{")
        self.assertEqual(self.status()["status"], "pending")
        self.assertFalse(list(self.base.rglob("receipt.json")))
        self.assertEqual(list((self.base / "runs").iterdir()), [child])

    def test_distinct_work_and_invalid_brief(self):
        self.call("wake", *self.item, script="assignment", data="null", ok=False)
        self.assertEqual(self.status()["status"], "unseen")
        first = self.wake()
        second = self.call("wake", *self.assignment, "orders/18", script="assignment", data=self.brief)
        self.assertNotEqual(first["run"], second["run"])
        self.assertNotEqual(first["operation"], second["operation"])
        self.assertEqual(self.status(), first)
        self.assertTrue(all(not p.stat().st_mode & 0o077 for p in self.base.rglob("*")))
