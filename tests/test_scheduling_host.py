"""One installed workspace, separate owner, scheduler, and health processes."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import signal
import subprocess
import sys

from test_workspace import WorkspaceCase


class SchedulingHostTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        self.simple["resources"] = {"guide": {"reference": "Installation walkthrough", "revision": "1"}}
        self.simple["workflows"]["pack"]["uses"] = {"guide": {"access": "read", "checks": ["install"]}}
        self.create(self.simple)
        self.name = "install-guide"
        self.brief = {"task": "Run the installation-guide walkthrough to a reviewed PR", "sources": ["guide"]}
        terms = dict(outcome="A new user verifies their installed version", evidence="Clean-home receipt",
                     sources=["guide"], judgment="Review the walkthrough", max_runs=4, urgency="Routine",
                     escalate_to="Guide owner", routine={"work": "walkthrough", "brief": self.brief},
                     decision_topics={"scope": {"questions": ["Proceed to a reviewed guide PR?"], "recommendation": "proceed",
                                                "default": "ask", "delivery": "interrupt"}},
                     grants=[dict(id="local", principal=f"{self.space}/pack", resource="pack", operation="start-run",
                                  audience="owner", max_runs=4, expires=self.when(86400))])
        digest = self.assign("rehearse", "pack", data=terms)["digest"]
        self.assign("activate", "pack", "--approve", digest, data=terms)

    @staticmethod
    def when(seconds=0):
        return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()

    def assign(self, cmd, *args, **kwargs):
        return self.call(cmd, self.space, self.name, *args, script="assignment", **kwargs)

    def host(self, cmd, *args, **kwargs):
        return self.call(cmd, self.space, self.name, *args, script="assignment_host", **kwargs)

    def enable(self, interval=60):
        self.host("probe")
        probe, = self.host("inbox")
        return self.host("activate", "--ack", probe["ack"], "--interval", interval)

    def wait_plan(self, reply_by, due, review_at):
        ask = {"ask": {"topic": "scope", "brief": self.brief, "reply_by": reply_by, "on_timeout": "park",
                       "review_at": review_at}}
        return dict(choice="Is guide verification unclear?", event="Walkthrough", observation="Read the install receipt",
                    source="guide", max_age_minutes=60, investigation_deadline=due, outcome_deadline=review_at,
                    yes=ask, no="wait", fallback={"defer": "No walkthrough evidence"})

    def test_activation_queue_downtime_and_concurrent_duplicate_delivery(self):
        self.assertEqual(self.host("status")["mode"], "manual-only")
        self.assertEqual(self.assign("controls")["scheduling"], "manual-only")
        self.host("probe")
        self.host("activate", "--ack", "not-delivered", ok=False)
        probe, = self.host("inbox")
        self.host("activate", "--ack", probe["ack"])
        self.host("activate", "--ack", probe["ack"], ok=False)
        args = ("enqueue", "fresh-install", "event-1", "--wake", "--at", self.when(-60))
        self.host(*args, data=self.brief)
        self.host(*args, data=self.brief)
        self.host(*args, data=dict(self.brief, task="different"), ok=False)
        with ThreadPoolExecutor(3) as pool:
            results = list(pool.map(lambda _: self.host("tick"), range(3)))
        self.assertEqual(sum(r["processed"] for r in results), 1)
        self.assertEqual(self.host("health")["duplicate_deliveries"], 1)
        self.assertEqual(len(list((self.base / "runs").iterdir())), 1)
        state = self.host("status")
        self.assertEqual(state["confirmed_runs"]["fresh-install"], self.assign("status", "fresh-install")["run"])
        self.assertEqual(state["driver_calls"], 1)
        self.host("disable")
        self.assertEqual(self.host("status")["mode"], "manual-only")

    def test_failed_dispatch_recovers_and_preserves_error(self):
        self.enable()
        self.host("enqueue", "later", "probe-1")
        failed = self.host("tick")
        self.assertEqual(failed["health"], "failing")
        self.assertEqual(failed["failures"], 1)
        self.assertIsNone(failed["last_success"])
        self.assign("wait", "later", data=self.wait_plan(self.when(45), self.when(60), self.when(90)))
        self.host("tick")
        state = self.host("health")
        self.assertEqual(state["health"], "healthy")
        self.assertEqual(state["last_failure"], failed["last_failure"])
        self.assertIsNotNone(state["next_wake"])

    def test_overdue_question_and_duplicate_owner_reply(self):
        self.enable()
        plan = self.wait_plan(self.when(-5), self.when(60), self.when(90))
        self.assign("wait", "guide", data=plan)
        observation = dict(source="guide", observed_at=self.when(-1), answer="yes", evidence="Fresh install verified")
        self.host("enqueue", "guide", "install-result", data=observation)
        result = self.host("tick")
        self.assertEqual(result["missed_deadlines"], [{"work": "guide", "deadline": "owner-reply"}])
        self.assertEqual(result["next_wake"], plan["yes"]["ask"]["review_at"])
        self.assertEqual(self.assign("status", "guide")["status"], "parked")
        inbox = self.host("inbox")
        self.assertCountEqual([row["kind"] for row in inbox], ["activation", "question", "deadline"])
        question = next(row for row in inbox if row["kind"] == "question")
        reply = dict(question=question["id"], scope="case", choice="proceed", note="Review this guide")
        answer = self.assign("reply", "guide", data=reply)
        self.assertEqual(self.assign("reply", "guide", data=reply), answer)
        self.host("enqueue", "guide", "install-result", data=observation)
        self.host("enqueue", "guide", "reply-received")
        replay = self.host("tick")
        self.assertEqual(replay["confirmed_runs"], {"guide": answer["receipt"]["run"]})
        self.assertIsNone(replay["next_wake"])
        self.assertEqual(replay["duplicate_deliveries"], 1)
        self.assertEqual(len(list((self.base / "runs").iterdir())), 1)
        self.assertEqual(self.host("inbox"), inbox)

    def test_quiet_tick_cannot_invoke_process_model_or_network(self):
        self.enable()
        self.host("enqueue", "walkthrough", "tomorrow", "--at", self.when(86400), "--wake", data=self.brief)
        driver = """
import runpy, sys
path = sys.argv.pop(1)
def audit(event, args):
    if event.startswith(('subprocess.', 'socket.', 'os.exec', 'os.spawn')) or event == 'os.system':
        raise AssertionError(event)
sys.addaudithook(audit)
runpy.run_path(path, run_name='__main__')
"""
        cmd = [sys.executable, "-I", "-B", "-c", driver, self.pkg/"scripts/assignment_host.py",
               "tick", self.space, self.name]
        result = json.loads(subprocess.check_output(cmd, env=self.env, cwd=self.home))
        self.assertEqual((result["processed"], result["driver_calls"]), (0, 0))
        self.assertIsNotNone(result["next_wake"])

    def test_parked_review_due_during_downtime_is_delivered_once(self):
        self.enable()
        # Catch up an investigation whose fallback asks the owner and whose review is also due.
        plan = self.wait_plan(self.when(-60), self.when(-90), self.when(-30))
        plan["fallback"] = plan["yes"]
        self.assign("wait", "guide", data=plan)
        for event in ("catch-up", "redelivery"):
            self.host("enqueue", "guide", event)
            self.assertIsNone(self.host("tick")["next_wake"])
        messages = self.host("inbox")
        self.assertCountEqual([m["kind"] for m in messages], ["activation", "question", "deadline", "review"])
        self.assertEqual(self.assign("status", "guide")["status"], "parked")

    def test_process_death_after_child_before_host_ack(self):
        self.enable()
        self.host("enqueue", "walkthrough", "same", "--wake", data=self.brief)
        driver = """
import os, signal, sys
sys.path.insert(0,sys.argv.pop(1))
import assignment_host as host
dispatch = host.assignment
def crash(*args):
    dispatch(*args)
    os.kill(os.getpid(),signal.SIGKILL)
host.assignment=crash
host.main()
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-c", driver, self.pkg/"scripts",
                                 "tick", self.space, self.name], env=self.env, cwd=self.home)
        self.assertEqual(result.returncode, -signal.SIGKILL)
        original = self.assign("status", "walkthrough")["run"]
        replay = self.host("tick")
        self.assertEqual(replay["confirmed_runs"], {"walkthrough": original})
        self.assertEqual(len(list((self.base / "runs").iterdir())), 1)
