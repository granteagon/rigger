"""Check the installed, read-only project and process reviews across fresh processes."""
import json

from test_intake import item, message
from test_workspace import WorkspaceCase


class CheckInTest(WorkspaceCase):
    def check(self, *args, **kwargs):
        return self.call("personal", *args, script="check_in", **kwargs)

    def capture(self, index, name, **items):
        self.call("personal", "capture", index, script="intake", data=message(name, **items))

    def test_empty_and_partial(self):
        result = self.check()
        self.assertFalse(result["items"])
        self.assertIsNone(result["goal"])
        self.assertIsNone(result["outcome"])
        self.assertEqual(result["findings"], [])
        result = self.check("--evidence", data={"gaps": ["Older messages unavailable"]})
        self.assertEqual(result["gaps"], ["Older messages unavailable"])
        self.assertFalse((self.home / ".rigger").exists())
        self.check("--since", 1, ok=False)
        self.check("--since", -1, ok=False)

    def test_shared_decision_and_reported_activity(self):
        self.capture(0, "plan", proof=item("Choose proof", "decide"), other=item("Pick date", "decide"),
                     labels=item("Labels", after=["proof"]), bags=item("Bags", after=["proof"]),
                     audit=item("Count"), purpose=item("Lower waste", "remember"))
        for index, op in enumerate(["claim", "done"], 1):
            self.call("personal", "advance", index, script="intake",
                      data=dict(op=op, key="audit", evidence="Counted five"))
        self.call("personal", "capture-only", 3, script="intake", data=message("draft", x=item("Secret")))
        def files():
            return {p: (p.read_bytes(), p.stat().st_mtime_ns)
                    for p in self.home.rglob("*") if p.is_file()}
        before = files()
        result = self.check("--since", 1)
        self.assertEqual(result["changed"], ["audit"])
        self.assertEqual(result["decisions"][0], dict(key="proof", waiting=["bags", "labels"]))
        self.assertEqual(result["items"]["labels"]["status"], "waiting")
        self.assertEqual(result["items"]["audit"]["status"], "done")
        self.assertEqual(result["items"]["audit"]["evidence"], "Counted five")
        self.assertEqual(result["items"]["purpose"]["source"], "plan")
        self.assertIsNone(result["outcome"])
        self.assertNotIn("Secret", json.dumps(result))
        self.assertEqual(self.check("--since", 4)["changed"], [])
        self.assertEqual(before, files())

    def test_changed_intent_and_withdrawn_evidence(self):
        self.capture(0, "batch", price=item("Secret amount", "remember"),
                     proof=item("Old price", uses=["price"]), work=item("Repack"))
        self.call("personal", "advance", 1, data=dict(key="work", op="hold", next="Await boxes",
                  evidence="Supplier delay"), script="intake")
        self.capture(2, "cancel", price=item("cancel", change="withdraw"))
        report = self.check()
        self.assertNotIn("price", json.dumps(report))
        self.assertEqual(report["items"]["proof"]["status"], "recheck")
        self.assertEqual(report["items"]["work"]["status"], "held")
        self.assertEqual(report["items"]["work"]["next"], "Await boxes")
        self.capture(3, "change", work=item("Inventory", change="replace"))
        self.assertNotIn("Supplier delay", json.dumps(self.check()))

    def test_isolation_and_damage(self):
        a, _ = self.repo("one")
        b, _ = self.repo("two")
        self.call("repo", "capture", 0, script="intake", cwd=a, data=message("first", order=item("Private")))
        self.assertIn("order", self.call("repo", cwd=a, script="check_in")["items"])
        self.assertFalse(self.call("repo", cwd=b, script="check_in")["items"])
        self.assertFalse(self.check()["items"])
        self.create(self.simple)
        self.assertFalse(self.call(self.space + ":pack", script="check_in")["items"])
        self.call(self.space + ":other", script="check_in", ok=False)
        next((self.home / ".rigger/intake").glob("*/*.json")).write_text("{}")
        self.call("repo", cwd=a, script="check_in", ok=False)

    def test_feedback_and_protected_decisions(self):
        def observation(kind, source):
            return dict(kind=kind, subject="copy", summary="Repeated question", source=source)
        a = observation("rigger", "review 1")
        packet = dict(observations=[a, a, observation("owner", "brief 1"), observation("drift", "plan"),
                                   observation("approval", "release 1"), observation("approval", "release 2")])
        self.assertFalse(self.check("--evidence", data=packet)["findings"])
        packet.update(goal=dict(summary="Sell tickets", source="brief"))
        packet["observations"].extend([observation("rigger", "review 2"), observation("owner", "brief 2")])
        default = self.check("--evidence", data=packet)
        self.assertEqual(default["review"], "project-health")
        self.assertEqual(default["findings"], [])
        self.assertEqual(default["goal"], packet["goal"])
        self.assertNotIn("Repeated question", json.dumps(default))
        report = self.check("--ways-of-working", "--evidence", data=packet)
        self.assertEqual(report["review"], "ways-of-working")
        self.assertEqual([x["kind"] for x in report["findings"]], ["rigger", "owner", "drift"])
        self.assertEqual(len(report["findings"][0]["evidence"]), 2)
        self.assertEqual(report["goal"], packet["goal"])
        self.assertIsNone(report["outcome"])
        packet["observations"].append(dict(a, summary="Contradiction"))
        self.check("--evidence", data=packet, ok=False)
        self.check("--evidence", data={"enable": "weekly"}, ok=False)
        self.assertFalse((self.home / ".rigger").exists())

    def test_health_keeps_evidence_without_trial_advice(self):
        outcome = dict(summary="Two late orders", source="dispatch")
        packet = dict(outcome=outcome, gaps=["missing baseline"],
                      trial=dict(measure="questions", baseline=4, target=1, observed=2,
                                 guard="passed", source="review"))
        report = self.check("--evidence", data=packet)
        self.assertEqual(report["outcome"], outcome)
        self.assertEqual(report["gaps"], packet["gaps"])
        self.assertNotIn("trial", report)
        self.capture(0, "work", pack=item("Pack two orders"))
        packet["observations"] = [dict(kind="rigger", subject="size",
                                       source=source, summary="Repeated question")
                                  for source in ("first", "second")]
        due = self.check("--since", 0, "--evidence", data=packet)
        self.assertEqual(due["changed"], ["pack"])
        self.assertFalse(due["findings"])
        self.assertNotIn("trial", due)
        self.assertEqual(due["outcome"], outcome)
        self.check("--ways", ok=False)
        self.check("--evidence", data={"review":"ways-of-working"}, ok=False)
        self.assertEqual(self.check()["index"], 1)

    def test_reassess_one_change(self):
        for target, observed, guard, expected in [(2, 2, "passed", "keep"), (2, 3, "passed", "adjust"),
                (2, 4, "passed", "stop"), (2, 1, "failed", "stop"), (2, None, "passed", "unknown"),
                (2, 0, "unknown", "unknown"), (6, 7, "passed", "keep"), (6, 5, "passed", "adjust")]:
            with self.subTest(target=target, observed=observed, guard=guard):
                trial = dict(measure="count", source="comparison", baseline=4,
                             target=target, observed=observed, guard=guard)
                self.assertEqual(self.check("--ways-of-working", "--evidence", data=dict(trial=trial))["trial"]["advice"], expected)
        self.assertFalse((self.home / ".rigger").exists())

    def test_effective_changes_since_last_review(self):
        self.capture(0, "plan", price=item("Old", "remember"), print_job=item("Print", uses=["price"]),
                     ship=item("Ship", after=["print_job"]), buy=item("Buy", priority=3))
        self.capture(1, "rethink", price=item("Cancel", change="withdraw"),
                     buy=item("Buy", priority=1, change="repeat"))
        report = self.check("--since", 1)
        self.assertEqual(set(report["changed"]), {"buy", "print_job", "ship"})
        self.assertNotIn("price", json.dumps(report))
        self.assertEqual(report["items"]["buy"]["priority"], 1)
        self.capture(2, "same", buy=item("Buy", priority=1, change="repeat"))
        self.assertEqual(self.check("--since", 2)["changed"], [])

    def test_workspace_read_waits_for_decision_writer(self):
        import fcntl
        import os
        import subprocess
        import sys
        scope = self.create(self.simple) + ":pack"
        fd = os.open(self.base, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            with subprocess.Popen([sys.executable, "-I", "-B", self.pkg / "scripts/check_in.py", scope],
                                  cwd=self.home, env=self.env, stdout=subprocess.PIPE) as reader:
                try:
                    with self.assertRaises(subprocess.TimeoutExpired):
                        reader.wait(timeout=0.5)
                finally:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                self.assertEqual(json.loads(reader.communicate(timeout=10)[0])["items"], {})
        finally:
            os.close(fd)

    def test_install_description_fits(self):
        line = (self.pkg / "SKILL.md").read_text().splitlines()[2]
        self.assertLessEqual(len(line.removeprefix("description: ")), 1024)
