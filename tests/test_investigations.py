"""Exercise deadline checks in fresh installed processes with an injected host clock."""
from concurrent.futures import ThreadPoolExecutor
import json
import signal
import subprocess
import sys
from unittest.mock import Mock

from test_workspace import WorkspaceCase


# Same command parser, storage and dispatch as the installed CLI. The offline host
# rejects attempts to contact a provider or spawn an external model/notification tool.
DRIVER = """
from datetime import datetime
import json, os, signal, sys
from pathlib import Path
scripts, clock, crash, *args = sys.argv[1:]
sys.path.insert(0, scripts)
import assignment, investigation
investigation.now = lambda: datetime.fromisoformat(clock)
def observe(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo', 'subprocess.Popen', 'os.system', 'os.posix_spawn'):
        raise AssertionError('unexpected external call: ' + event)
sys.addaudithook(observe)
if crash:
    link = os.link
    def interrupt(src, dst, *args, **kwargs):
        if Path(dst).name == crash:
            os.kill(os.getpid(), signal.SIGKILL)
        return link(src, dst, *args, **kwargs)
    os.link = interrupt
sys.argv = ['assignment', *args]
try:
    print(json.dumps(assignment.main()))
except (ValueError, OSError) as exc:
    sys.exit(str(exc))
"""


class InvestigationTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.simple["resources"] = {"orders": {"reference": "Order counts", "revision": "1"}}
        self.simple["workflows"]["pack"]["uses"] = {"orders": {"access": "read", "checks": ["count"]}}
        self.simple["workflows"]["pack"]["handoffs"] = {"audit": "Reviewed count"}
        self.simple["workflows"]["audit"] = {"factory": "shop", "purpose": "Audit count"}
        self.create(self.simple)
        self.item = (self.space, "orders-check", "checkout")
        self.call("create", *self.item[:2], "pack", script="assignment")
        self.plan = {"choice": "Does checkout need investigation?", "event": "Order count changes",
                     "observation": "Read the existing order counter", "source": "orders",
                     "max_age_minutes": 24 * 60 * 8, "investigation_deadline": self.day(9),
                     "outcome_deadline": self.day(15), "yes": self.brief, "no": "wait",
                     "fallback": dict(self.brief, task="Prepare a diagnostic walkthrough")}

    @staticmethod
    def day(day):
        return f"2026-12-{day:02d}T12:00:00+00:00"

    def command(self, command, day, data=None, crash="", ok=True):
        clock = self.day(day) if isinstance(day, int) else day
        result = subprocess.run([sys.executable, "-I", "-B", "-c", DRIVER, self.pkg / "scripts",
                                 clock, crash, command, *self.item], cwd=self.home, env=self.env,
                                input=json.dumps(data) if data is not None else "",
                                text=True, capture_output=True, timeout=10)
        if crash:
            self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)
        elif ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(result.stderr)
            return json.loads(result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0)
            return result.stderr

    def observation(self, day, answer):
        return {"source": "orders", "observed_at": self.day(day), "answer": answer,
                "evidence": "order-count export, summary row"}

    def test_quiet_week_and_single_overdue_fallback(self):
        self.command("wait", 1, self.plan)
        evidence = self.observation(1, "no")
        # Counting host adapters. A confirmed child is eligible for model work;
        # quiet checks return to the scheduler. The expired check is a positive control.
        model = Mock()
        notify = Mock()

        def deliver(result):
            if result.get("receipt", {}).get("status") == "confirmed":
                model(result["receipt"]["run"])
            if result.get("notification"):
                notify(result["notification"])

        for day in range(1, 8):
            checked = self.command("check", day, evidence)
            deliver(checked)
            self.assertEqual(checked["status"], "waiting")
            self.assertEqual(checked["investigation"]["last_check"], self.day(day))
            self.assertEqual(checked["next_due"], self.day(9))
        self.assertEqual(self.command("status", 9), checked)  # No implicit wake, even when due.
        model.assert_not_called()
        notify.assert_not_called()
        self.assertEqual(list((self.base / "runs").iterdir()), [])

        self.command("check", 9, crash="receipt.json")
        first_child, = (self.base / "runs").iterdir()
        pending = self.command("status", 10)
        self.assertEqual(pending["status"], "pending")
        self.assertEqual(pending["next_due"], self.day(9))
        self.assertEqual(pending["investigation"]["decision"]["at"], self.day(9))
        with ThreadPoolExecutor(max_workers=4) as pool:
            replies = list(pool.map(lambda _: self.command("check", 10, self.observation(10, "yes")), range(4)))
        reply = replies[0]
        self.assertTrue(all(other == reply for other in replies))
        deliver(reply)
        self.assertEqual(reply["status"], "confirmed")
        self.assertEqual(reply["investigation"]["decision"]["branch"], "fallback")
        self.assertEqual(reply["receipt"]["run"], self.space + "/" + first_child.name)
        start = self.call("resume", reply["receipt"]["run"])["history"][0]
        self.assertEqual(start["content"], self.plan["fallback"])
        self.assertEqual(self.command("check", 15), reply)
        model.assert_called_once_with(reply["receipt"]["run"])
        notify.assert_not_called()
        self.assertEqual(list((self.base / "runs").iterdir()), [first_child])

        self.review(start["run"], {"summary": "Count checked", "checks": {"orders": {"count": "verified"}}})
        self.call("handoff", start["run"], "audit", data=self.brief)
        self.assertEqual(self.command("status", 15), reply)
        self.assertEqual(reply["investigation_deadline"], self.day(9))
        self.assertEqual(reply["investigation"]["plan"]["outcome_deadline"], self.day(15))

    def test_decision_before_child_remains_due_across_restart(self):
        self.command("wait", 1, self.plan)
        self.command("check", 9, crash="intent.json")
        self.assertEqual(list((self.base / "runs").iterdir()), [])
        pending = self.command("status", 10)
        self.assertEqual(pending["next_due"], self.day(9))
        self.assertEqual(pending["status"], "pending")
        finished = self.command("check", 10)
        self.assertIsNone(finished["next_due"])
        self.assertEqual(finished["investigation"]["decision"], pending["investigation"]["decision"])
        self.assertEqual(len(list((self.base / "runs").iterdir())), 1)
        self.assertEqual(self.command("check", 12), finished)

    def test_fresh_authorized_observation_and_quiet_gaps(self):
        self.plan["max_age_minutes"] = 30
        self.command("wait", 1, self.plan)
        self.assertIn("unselected", self.command("check", 2, dict(self.observation(2, "yes"),
                                                                 source="private"), ok=False))
        self.assertEqual(self.command("check", 2, self.observation(1, "yes"))["status"], "waiting")
        self.assertEqual(self.command("check", 3, self.observation(3, "unknown"))["status"], "waiting")
        self.assertIn("future", self.command("check", 4, self.observation(5, "yes"), ok=False))
        self.assertEqual(self.command("check", 4, self.observation(2, "yes"))["status"], "waiting")
        hit = self.command("check", 5, self.observation(5, "yes"))
        self.assertEqual(hit["investigation"]["decision"]["branch"], "yes")
        self.assertEqual(self.call("resume", hit["receipt"]["run"])["history"][0]["content"], self.brief)

    def test_equivalent_answers_take_delegated_step(self):
        self.plan["no"] = self.plan["yes"]
        self.command("wait", 1, self.plan)
        result = self.command("check", 1)
        self.assertEqual(result["status"], "confirmed")
        self.assertIn("same step", result["receipt"]["reason"])
        self.assertEqual(self.command("check", 12), result)

    def test_explicit_extension_and_deliberate_deferral(self):
        self.plan["fallback"] = {"defer": "Reconsider at next pricing review"}
        self.command("wait", 1, self.plan)
        request = {"expected_evidence": "new cohort", "arrival": self.day(10),
                   "cost_of_delay": "One more day of unmeasured orders", "authority": "Jess",
                   "investigation_deadline": self.day(11)}
        self.assertIn("owner", self.command("extend", 3, dict(request, authority="other"), ok=False))
        self.assertIn("within", self.command("extend", 3, dict(request, investigation_deadline=self.day(16)), ok=False))
        extended = self.command("extend", 3, request)
        self.assertEqual(self.command("extend", 4, request), extended)
        self.assertEqual(self.command("wait", 5, self.plan), extended)
        self.assertIn("different", self.command("wait", 5, dict(self.plan, outcome_deadline=self.day(18)), ok=False))
        self.assertIn("use check", self.command("wake", 5, self.brief, ok=False))
        self.assertEqual(self.command("check", 9)["next_due"], self.day(11))
        self.assertIn("before", self.command("extend", 11, dict(request, investigation_deadline=self.day(12)), ok=False))
        decision = self.command("check", 11)
        self.assertEqual(decision["status"], "deferred")
        self.assertEqual(decision["reason"], self.plan["fallback"]["defer"])
        self.assertEqual(decision["investigation"]["extensions"], [request])
        self.assertEqual(self.command("check", 12), decision)
        self.assertEqual(list((self.base / "runs").iterdir()), [])
