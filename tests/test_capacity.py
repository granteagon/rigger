"""Public assignment CLI in separate processes with a disposable workspace and meter."""
from concurrent.futures import ThreadPoolExecutor
import json
import signal
import subprocess
import sys

from test_workspace import WorkspaceCase


# Clock, failure and process-death controls belong to the test harness alone.
DRIVER = """
from datetime import datetime
import json, os, signal, sys
scripts, clock, fault, *args = sys.argv[1:]
sys.path.insert(0, scripts)
import assignment, capacity, investigation, sandbox_meter
investigation.now = lambda: datetime.fromisoformat(clock)
record = capacity.record
def checkpoint(base, index, item, status, *args, **kwargs):
    record(base, index, item, status, *args, **kwargs)
    if fault == status:
        os.kill(os.getpid(), signal.SIGKILL)
capacity.record = checkpoint
consume = sandbox_meter.consume
def meter(base, item):
    if fault == 'refuse':
        return None
    result = consume(base, item)
    if fault == 'effect':
        os.kill(os.getpid(), signal.SIGKILL)
    if fault == 'timeout':
        raise TimeoutError()
    return result
sandbox_meter.consume = meter
if fault == 'unavailable':
    sandbox_meter.supports = lambda item: False
sys.argv = ['assignment', *args]
try:
    print(json.dumps(assignment.main()))
except (ValueError, OSError) as exc:
    sys.exit(str(exc))
"""


class MeterCase(WorkspaceCase):
    period = "month"

    def setUp(self):
        super().setUp()
        self.simple["resources"] = {"jobs": {"reference": "Job list", "revision": "1"}}
        self.simple["workflows"]["pack"]["uses"] = {"jobs": {"access": "read", "checks": ["count"]}}
        self.create(self.simple)
        self.clock = "2026-12-31T23:50:00+00:00"
        self.brief = dict(task="Prepare a list", sources=["jobs"])
        self.grant = dict(id="trial", principal=self.space + "/pack", resource="pack", operation="meter-test",
                          audience="owner", unit="credits", max_amount=60, expires="2027-02-01T00:00:00+00:00")
        self.policy = dict(unit="credits", period=self.period, limit=100,
                           assignments={"routine": dict(limit=80, priority=1), "urgent": dict(limit=75, priority=2)})
        for name in self.policy["assignments"]:
            terms = dict(outcome="Handle jobs", evidence="Job count", sources=["jobs"], judgment="Pick job",
                         max_runs=3, urgency="Today", escalate_to="Owner", routine=dict(work="one", brief=self.brief),
                         grants=[self.grant])
            preview = self.cli("rehearse", name, "pack", data=terms)
            self.assertIn("meter-test", preview["enforced_operations"])
            self.cli("activate", name, "pack", "--approve", preview["digest"], data=terms)
        self.cli("set-capacity", data=self.policy)

    def cli(self, command, *args, data=None, fault="", ok=True):
        result = subprocess.run([sys.executable, "-I", "-B", "-c", DRIVER, self.pkg / "scripts",
                                 self.clock, fault, command, self.space, *args], cwd=self.home, env=self.env,
                                input=json.dumps(data), capture_output=True, text=True, timeout=15)
        if fault in ("reserved", "unknown", "effect", "settled"):
            self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)
        elif ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr

    def queue(self, name, work, amount, **kwargs):
        return self.cli("request", name, work, data=dict(amount=amount, grant="trial", unit="credits"), **kwargs)

    def effects(self):
        return list((self.base / "capacity" / "meter").glob("*.json"))


class DailyCapacityTest(MeterCase):
    period = "day"

    def test_daily_accounting(self):
        self.clock = "2026-12-16T03:00:00+05:00"
        self.queue("urgent", "daily", 40)
        self.cli("execute", "urgent", "daily")
        self.assertEqual(self.cli("capacity")["end"], "2026-12-16T00:00:00+00:00")
        self.clock = "2026-12-16T00:00:00+00:00"
        self.assertEqual(self.cli("capacity")["shared"]["available"], 100)
        self.assertEqual(self.cli("execute", "urgent", "daily")["status"], "settled")
        self.assertEqual(len(self.effects()), 1)


class CapacityTest(MeterCase):
    def test_policy_and_scope(self):
        self.assertEqual(self.cli("set-capacity", data=self.policy), self.policy)
        for entry in (dict(limit=True), dict(limit=90), dict(period="week"), dict(assignments={}),
                      dict(assignments={"routine": dict(priority=False, limit=5)})):
            self.cli("set-capacity", data=dict(self.policy, **entry), ok=False)
        self.assertEqual(self.cli("wake", "urgent", "one", data=self.brief)["status"], "manual")
        grant = dict(self.grant, id="start", operation="start-run", max_runs=1)
        del grant["unit"], grant["max_amount"]
        self.cli("grant", "urgent", data=grant)
        for change in (dict(unit="hours"), dict(grant="start"), dict(amount=True), dict(amount=61), dict(amount=-1)):
            request = dict(grant="trial", unit="credits", amount=20)
            request.update(change)
            self.cli("request", "urgent", "one", data=request, ok=False)
        self.assertFalse(self.cli("capacity")["operations"])
        queued = self.queue("urgent", "one", 10)
        self.assertEqual(queued, self.queue("urgent", "one", 10))
        self.queue("urgent", "one", 20, ok=False)
        self.assertFalse(self.effects())

    def test_race(self):
        self.queue("routine", "earlier", 50)
        self.cli("execute", "routine", "earlier")
        for name in ("routine", "urgent"):
            self.queue(name, "last", 30)
        with ThreadPoolExecutor(2) as pool:
            loser, winner = pool.map(lambda name: self.cli("execute", name, "last"), ["routine", "urgent"])
        self.assertEqual(winner["status"], "settled")
        self.assertEqual(loser["status"], "deferred")
        self.assertIn(loser["reason"], ("earlier eligible request", "shared limit"))
        self.assertEqual(loser["next_review"], "2027-01-01T00:00:00+00:00")
        self.assertEqual(self.cli("execute", "urgent", "last"), winner)
        self.assertEqual(self.cli("reconcile", "urgent", "last"), winner)
        summary = self.cli("capacity")
        deferred = next(row for row in summary["operations"] if row["operation"] == loser["operation"])
        self.assertEqual(deferred["status"], "deferred")
        self.assertEqual(deferred["reason"], "shared limit")
        self.assertEqual(deferred["next_review"], loser["next_review"])
        self.assertEqual(summary["shared"], dict(limit=100, reserved=0, settled=80, available=20))
        self.assertEqual(summary["assignments"]["routine"]["available"], 30)
        self.assertEqual(summary["assignments"]["urgent"]["settled"], 30)
        self.assertEqual(len(self.effects()), 2)
        events = [json.loads(p.read_text()) for p in sorted((self.base / "capacity/events").glob("*.json"))]
        self.assertEqual([e["status"] for e in events if e["operation"] == winner["operation"]],
                         ["queued", "reserved", "unknown", "settled"])

    def test_limits(self):
        self.queue("urgent", "first", 55)
        self.queue("urgent", "second", 25)
        self.assertEqual(self.cli("reserve", "urgent", "second")["reason"], "earlier eligible request")
        held = self.cli("reserve", "urgent", "first")
        self.assertEqual(self.cli("reserve", "urgent", "first"), held)
        self.assertEqual(self.cli("reserve", "urgent", "second")["reason"], "assignment limit")
        self.queue("routine", "other", 50)
        self.assertEqual(self.cli("execute", "routine", "other")["reason"], "shared limit")
        self.assertEqual(self.cli("capacity")["shared"], dict(limit=100, settled=0, reserved=55, available=45))
        self.assertFalse(self.effects())
        self.assertEqual(self.cli("execute", "urgent", "first", fault="refuse")["status"], "failed")
        self.assertEqual(self.cli("capacity")["shared"]["available"], 100)
        self.assertEqual(self.cli("execute", "routine", "other")["status"], "settled")

    def test_recovery(self):
        for cut in ("reserved", "unknown", "effect", "settled", "timeout"):
            args = ("urgent", cut)
            self.queue(*args, 10)
            self.cli("execute", *args, fault=cut)
            result = self.cli("execute", *args)
            if cut in ("reserved", "settled"):
                self.assertEqual(result["status"], "settled")
            else:
                self.assertEqual(result["status"], "unknown")
                self.assertEqual(self.cli("capacity")["shared"]["reserved"], 10)
                resolved = self.cli("reconcile", *args)
                self.assertEqual(resolved["status"], "failed" if cut == "unknown" else "settled")
                self.assertEqual(self.cli("execute", *args), resolved)
        self.assertEqual(len(self.effects()), 4)
        self.assertEqual(self.cli("capacity")["shared"], dict(limit=100, settled=40, reserved=0, available=60))

    def test_conflicting_receipt(self):
        self.queue("routine", "lost", 40)
        self.cli("execute", "routine", "lost", fault="timeout")
        path, = self.effects()
        receipt = json.loads(path.read_text())
        for bad in (None, dict(receipt, operation="unrelated"), dict(receipt, amount=2)):
            path.write_text(json.dumps(bad))
            self.cli("reconcile", "routine", "lost", ok=False)
            self.assertEqual(self.cli("capacity")["shared"]["reserved"], 40)
        path.write_text(json.dumps(receipt))
        self.cli("revoke", "routine", "trial")
        self.assertEqual(self.cli("reconcile", "routine", "lost")["receipt"], receipt)

    def test_rollover(self):
        self.queue("urgent", "pending", 40)
        self.cli("reserve", "urgent", "pending")
        self.queue("routine", "unknown", 30)
        self.cli("execute", "routine", "unknown", fault="timeout")
        self.queue("urgent", "done", 20)
        self.cli("execute", "urgent", "done")
        self.assertEqual(self.cli("capacity")["shared"]["available"], 10)
        self.clock = "2027-01-01T00:00:00+00:00"
        self.assertEqual(self.cli("capacity")["shared"], dict(limit=100, settled=0, reserved=70, available=30))
        self.queue("routine", "new", 40)
        self.assertEqual(self.cli("execute", "routine", "new")["status"], "deferred")
        self.cli("reconcile", "routine", "unknown")
        self.assertEqual(self.cli("capacity")["shared"]["available"], 60)
        self.cli("execute", "urgent", "pending")
        self.cli("execute", "routine", "new")
        self.assertEqual(self.cli("capacity")["shared"], dict(limit=100, settled=80, reserved=0, available=20))
        self.clock = "2026-12-31T23:55:00+00:00"
        self.assertIn("clock predates", self.cli("reserve", "routine", "new", ok=False))

    def test_paused_priority_and_concurrent_duplicates(self):
        self.queue("urgent", "first", 60)
        self.queue("routine", "eligible", 55)
        self.cli("pause", "urgent")
        with ThreadPoolExecutor(3) as pool:
            answers = list(pool.map(lambda _: self.cli("execute", "routine", "eligible"), range(3)))
        self.assertEqual(answers, [answers[0]] * 3)
        self.assertEqual(answers[0]["status"], "settled")
        self.assertEqual(len(self.effects()), 1)
        self.assertEqual(self.cli("capacity")["shared"]["settled"], 55)

    def test_controls(self):
        self.queue("routine", "pending", 20)
        self.cli("reserve", "routine", "pending")
        for scope in ([], ["routine"]):
            self.cli("pause", *scope)
            self.assertEqual(self.cli("execute", "routine", "pending")["status"], "held")
            self.assertEqual(self.cli("capacity")["shared"]["reserved"], 20)
            self.cli("resume", *scope)
        self.cli("revoke", "routine", "trial")
        self.assertIn("revoked", self.cli("execute", "routine", "pending")["reason"])
        self.queue("urgent", "unsupported", 20)
        self.cli("reserve", "urgent", "unsupported")
        self.assertIn("cannot enforce", self.cli("execute", "urgent", "unsupported", fault="unavailable")["reason"])
        self.queue("urgent", "expired", 20)
        self.cli("reserve", "urgent", "expired")
        self.clock = self.grant["expires"]
        self.assertIn("expired", self.cli("execute", "urgent", "expired")["reason"])
        self.assertFalse(self.effects())
        self.assertEqual(self.cli("capacity")["shared"]["available"], 100)
