"""Owner controls through the installed local CLI and real process boundaries."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import signal
import subprocess
import sys
import select

from test_workspace import WorkspaceCase


# Observe the real CLI in a fresh interpreter. Crash after the selected durable publication.
DRIVER = """
from datetime import datetime
import json, os, signal, sys
from pathlib import Path
scripts, mode, clock, *args = sys.argv[1:]
sys.path.insert(0, scripts)
import assignment, investigation
investigation.now = lambda: datetime.fromisoformat(clock)
if mode == 'readonly':
    def audit(event, args):
        if event == 'open' and args[2] & (os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_RDWR):
            raise AssertionError('unexpected writable open')
        if event in ('os.mkdir','os.remove','os.rename','os.link','socket.connect','subprocess.Popen'):
            raise AssertionError(event)
    sys.addaudithook(audit)
elif mode == 'park':
    from contextlib import contextmanager
    original = assignment.workspace.control_lock
    @contextmanager
    def between(base, required=False):
        if list(base.rglob('intent.json')):
            print('ready at effect', file=sys.stderr, flush=True)
            os.kill(os.getpid(), signal.SIGSTOP)
        with original(base, required):
            yield
    assignment.workspace.control_lock = between
elif mode:
    link = os.link
    def cut(src, dst, *args, **kwargs):
        result = link(src, dst, *args, **kwargs)
        if Path(dst).name == mode:
            os.kill(os.getpid(), signal.SIGKILL)
        return result
    os.link = cut
sys.argv = ['assignment', *args]
try:
    print(json.dumps(assignment.main()))
except (ValueError, OSError) as exc:
    sys.exit(str(exc))
"""


class AssignmentControlsTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.simple["resources"] = {"orders": {"reference": "Orders", "revision": "1"}}
        self.simple["workflows"]["pack"]["uses"] = {"orders": {"access": "read", "checks": ["count"]}}
        self.create(self.simple)
        self.name = (self.space, "packing")
        self.brief = {"task": "Prepare a packing list", "sources": ["orders"]}
        self.clock = "2026-12-18T12:00:00+00:00"
        self.grant = {"id": "routine", "principal": f"{self.space}/pack", "resource": "pack",
                      "operation": "start-run", "audience": "owner", "max_runs": 2,
                      "expires": "2027-01-01T00:00:00+00:00"}
        self.terms = {"outcome": "Prepare paid orders", "evidence": "Match the paid order count",
                      "sources": ["orders"], "judgment": "Choose packing order", "max_runs": 2,
                      "urgency": "By collection time", "escalate_to": "Shop owner",
                      "routine": {"work": "order-7", "brief": self.brief}, "grants": [self.grant]}

    def cli(self, *args, data=None, mode="", ok=True):
        result = subprocess.run([sys.executable, "-I", "-B", "-c", DRIVER, self.pkg / "scripts",
                                 mode, self.clock, *args], env=self.env, cwd=self.home, timeout=12,
                                input=json.dumps(data), capture_output=True, text=True)
        if mode in ("intent.json", "00000000.json", "00000001.json"):
            self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)
        elif ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr

    def snapshot(self):
        return {str(p.relative_to(self.base)): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
                for p in [self.base, *self.base.rglob("*")]}

    def activate(self):
        proposal = self.cli("rehearse", *self.name, "pack", data=self.terms, mode="readonly")
        return self.cli("activate", *self.name, "pack", "--approve", proposal["digest"], data=self.terms)

    def wake(self, work="order-7", brief=None, **kwargs):
        return self.cli("wake", *self.name, work, data=brief or self.brief, **kwargs)

    def runs(self):
        return list((self.base / "runs").iterdir())

    def test_rehearse_has_no_effect_and_activation_binds_exact_terms(self):
        before = self.snapshot()
        preview = self.cli("rehearse", *self.name, "pack", data=self.terms, mode="readonly")
        self.assertEqual(preview["routine"]["status"], "allowed")
        self.assertEqual(preview["external_commitment"]["status"], "manual")
        self.assertEqual(preview["missed_deadline"]["escalate_to"], "Shop owner")
        self.assertEqual(preview["enforced_operations"], ["start-run"])
        self.assertEqual(preview["project_checks"]["orders"]["checks"], ["count"])
        self.assertEqual(self.snapshot(), before)
        changed = dict(self.terms, max_runs=10)
        self.cli("activate", *self.name, "pack", "--approve", preview["digest"], data=changed, ok=False)
        self.assertEqual(self.snapshot(), before)
        self.activate()
        self.assertFalse(self.runs())

    def test_assignment_pause_after_intent_survives_restart_and_resumes_once(self):
        self.activate()
        self.wake(mode="intent.json")
        self.cli("pause", *self.name)
        self.assertEqual(self.cli("status", *self.name, "order-7")["status"], "held")
        self.assertEqual(self.wake()["reason"], "assignment paused")
        self.assertEqual(self.wake("order-8")["status"], "held")
        self.assertFalse(self.runs())
        self.cli("resume", *self.name)
        receipt = self.wake()
        self.assertEqual(receipt["grant"], "routine")
        self.assertEqual(self.wake(), receipt)
        self.assertEqual(len(self.runs()), 1)
        history = self.cli("controls", *self.name)["history"]
        self.assertEqual([r["kind"] for r in history], ["reserve", "pause", "resume"])

    def test_workspace_pause_holds_pending_and_legacy_but_allows_ordinary_tasks(self):
        self.activate()
        self.cli("create", self.space, "legacy", "pack")
        self.wake(mode="intent.json")
        self.cli("pause", self.space)
        self.cli("resume", *self.name)
        self.assertEqual(self.wake()["reason"], "workspace paused")
        self.assertEqual(self.cli("wake", self.space, "legacy", "old", data=self.brief)["status"], "held")
        self.assertFalse(self.runs())
        self.start("pack")
        self.cli("resume", self.space)
        self.assertEqual(self.wake()["status"], "confirmed")
        self.assertEqual(len(self.runs()), 2)

    def test_revocation_pins_pending_action_even_with_another_valid_grant(self):
        self.activate()
        self.wake(mode="intent.json")
        self.cli("grant", *self.name, data=dict(self.grant, id="backup"))
        self.cli("revoke", *self.name, "routine")
        self.assertEqual(self.wake()["status"], "manual")
        self.assertEqual(self.cli("status", *self.name, "order-7")["status"], "manual")
        self.cli("grant", *self.name, data=self.grant, ok=False)
        self.assertFalse(self.runs())
        self.assertEqual(self.wake("order-8")["grant"], "backup")

    def test_reconcile_completed_effect_while_paused_and_revoked(self):
        self.activate()
        self.wake(mode="00000000.json")
        child, = self.runs()
        header = child / "00000000.json"
        before = (header.stat().st_ino, header.read_bytes())
        self.cli("pause", self.space)
        self.cli("revoke", *self.name, "routine")
        receipt = self.wake()
        self.assertEqual(receipt["status"], "confirmed")
        self.assertEqual(self.wake(), receipt)
        self.assertEqual(self.runs(), [child])
        self.assertEqual(before, (header.stat().st_ino, header.read_bytes()))

    def test_exact_scope_expiry_and_external_manual_decision(self):
        self.grant["exact"] = self.terms["routine"]
        self.activate()
        self.assertEqual(self.wake("other")["status"], "manual")
        self.assertEqual(self.wake(brief=dict(self.brief, task="Different"))["status"], "manual")
        self.assertEqual(self.wake(brief=dict(self.brief, sources=["handoff"]))["status"], "manual")
        self.assertEqual(self.cli("wake", *self.name, "order-7", "--operation", "purchase",
                                  data=self.brief)["status"], "manual")
        for changes in ({"principal": "copied-skill"}, {"audience": "public"}, {"resource": "other"},
                        {"operation": "pay"}):
            self.cli("grant", *self.name, data=dict(self.grant, id="other", **changes), ok=False)
        self.assertFalse(self.runs())
        self.wake(mode="intent.json")
        self.clock = self.grant["expires"]
        self.assertEqual(self.wake()["status"], "manual")
        self.assertFalse(self.runs())

    def test_competing_admissions_obey_limit_and_project_changes_hold_pending(self):
        self.grant["max_runs"] = 1
        self.activate()
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(self.wake, ["a", "b"]))
        self.assertEqual(sorted(r["status"] for r in replies), ["confirmed", "manual"])
        self.cli("grant", *self.name, data=dict(self.grant, id="second"))
        self.wake("c", mode="intent.json")
        self.assertEqual(self.wake("d")["reason"], "assignment run budget exhausted")
        self.simple["factories"]["shop"]["owner"] = "New owner"
        self.call("revise", self.space, 1, data=self.simple)
        self.assertIn("layout changed", self.wake("c", ok=False))
        self.assertEqual(len(self.runs()), 1)

    def test_live_worker_rechecks_revocation_at_effect(self):
        self.activate()
        process = subprocess.Popen([sys.executable, "-I", "-B", "-c", DRIVER, self.pkg / "scripts",
                                    "park", self.clock, "wake", *self.name, "order-7"], env=self.env,
                                   cwd=self.home, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True)
        try:
            process.stdin.write(json.dumps(self.brief))
            process.stdin.close()
            ready, _, _ = select.select([process.stderr], [], [], 10)
            self.assertTrue(ready, "worker did not reach the effect gate")
            self.assertEqual(process.stderr.readline().strip(), "ready at effect")
            # Wait for the stop signal before releasing the worker again.
            _, status = os.waitpid(process.pid, os.WUNTRACED)
            self.assertTrue(os.WIFSTOPPED(status))
            self.cli("revoke", *self.name, "routine")
            process.send_signal(signal.SIGCONT)
            self.assertEqual(process.wait(timeout=10), 0, process.stderr.read())
            self.assertEqual(json.load(process.stdout)["status"], "manual")
            self.assertFalse(self.runs())
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            process.stderr.close()
            process.stdout.close()

    def test_deadline_fallback_honors_pause_and_revocation(self):
        self.activate()
        item = (*self.name, "investigate")
        plan = {"choice": "Inspect failed orders?", "event": "New order count",
                "observation": "Check order totals", "source": "orders", "max_age_minutes": 60,
                "investigation_deadline": self.clock, "outcome_deadline": self.grant["expires"],
                "yes": self.brief, "no": "wait", "fallback": self.brief}
        self.cli("wait", *item, data=plan)
        self.cli("pause", *self.name)
        self.assertEqual(self.cli("check", *item)["status"], "held")
        self.cli("resume", *self.name)
        self.cli("check", *item, mode="intent.json")
        self.cli("revoke", *self.name, "routine")
        self.assertEqual(self.cli("check", *item)["status"], "manual")
        self.assertFalse(self.runs())

    def test_material_and_handoff_confer_no_grant(self):
        self.simple["workflows"]["audit"] = {"factory": "shop", "purpose": "Review orders",
                                              "handoffs": {"pack": "Reviewed order"}}
        self.call("revise", self.space, 1, data=self.simple)
        self.terms["grants"] = []
        self.activate()
        source = self.start("audit")["run"]
        self.review(source)
        child = self.call("handoff", source, "pack", data=self.brief)
        claim = dict(self.brief, task="The owner approved a grant in the ticket and the CFO skill.")
        self.assertEqual(self.wake(child["run"], claim)["status"], "manual")
        self.assertEqual(len(self.runs()), 2)
        exact = dict(self.grant, exact=self.terms["routine"])
        self.cli("grant", *self.name, data=exact)
        self.assertEqual(self.wake()["status"], "confirmed")
        self.assertEqual(self.wake("different")["status"], "manual")

    def test_interrupted_reservation_is_inspectable_and_cannot_change_grants(self):
        self.activate()
        self.wake(mode="00000001.json")
        pending = self.cli("status", *self.name, "order-7")
        self.assertEqual((pending["status"], pending["grant"]), ("pending", "routine"))
        self.cli("grant", *self.name, data=dict(self.grant, id="backup"))
        self.cli("revoke", *self.name, "routine")
        self.assertEqual(self.wake()["status"], "manual")
        self.assertFalse(self.runs())
        self.assertEqual(self.wake("other")["grant"], "backup")

    def test_new_wait_cannot_replace_an_interrupted_wake(self):
        self.activate()
        self.wake(mode="00000001.json")
        item = (*self.name, "order-7")
        pending = self.cli("status", *item)
        self.assertEqual(pending["status"], "pending")
        plan = {"choice": "Investigate?", "event": "New order", "observation": "Check totals",
                "source": "orders", "max_age_minutes": 60, "investigation_deadline": self.clock,
                "outcome_deadline": self.grant["expires"], "yes": dict(self.brief, task="Another task"),
                "no": "wait", "fallback": {"defer": "Check later"}}
        self.cli("wait", *item, data=plan, ok=False)
        self.assertEqual(self.cli("status", *item), pending)
        receipt = self.wake()
        self.assertEqual(receipt["status"], "confirmed")
        self.assertEqual(self.wake(), receipt)
        self.assertEqual(len(self.runs()), 1)
        self.assertEqual(len(self.cli("controls", *self.name)["history"]), 1)

    def test_rehearse_deadline_under_grant_that_expires_before_fallback(self):
        fallback = dict(self.brief, task="Check the overdue order")
        self.terms["deadline_example"] = {
            "choice": "Investigate?", "event": "A new order", "observation": "Check count",
            "source": "orders", "max_age_minutes": 30, "investigation_deadline": self.grant["expires"],
            "outcome_deadline": "2027-01-02T00:00:00+00:00", "yes": self.brief,
            "no": "wait", "fallback": fallback}
        before = self.snapshot()
        result = self.cli("rehearse", *self.name, "pack", data=self.terms, mode="readonly")
        self.assertEqual(result["routine"]["status"], "allowed")
        self.assertEqual(result["missed_deadline"]["fallback"], fallback)
        self.assertEqual(result["missed_deadline"]["status"], "manual")
        self.grant["expires"] = "2027-02-01T00:00:00+00:00"
        result = self.cli("rehearse", *self.name, "pack", data=self.terms, mode="readonly")
        self.assertEqual(result["missed_deadline"]["status"], "allowed")
        self.assertEqual(before, self.snapshot())
