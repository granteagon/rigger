"""Paid and unpaid orders through the same installed assignment, one CLI process per call."""
from concurrent.futures import ThreadPoolExecutor
import json
import signal
import subprocess
import sys

from test_assignment_controls import DRIVER
from test_workspace import WorkspaceCase


class OwnerQuestionTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.simple["resources"] = {"orders": {"reference": "Payment register", "revision": "1"}}
        self.simple["workflows"]["pack"]["uses"] = {"orders": {"access": "read", "checks": ["count"]}}
        self.simple["workflows"]["audit"] = {"factory": "shop", "purpose": "Audit orders"}
        self.create(self.simple)
        self.name = (self.space, "packing")
        self.at = "2026-12-18T12:00:00+00:00"
        self.due = "2026-12-18T17:00:00+00:00"
        self.review_at = "2026-12-19T09:00:00+00:00"
        self.topic = {"questions": ["Can this order be packed on invoice terms?",
                                    "Should we use its existing delivery instructions?"],
                      "recommendation": "park", "default": "ask", "delivery": "digest"}
        self.terms = {"outcome": "Pack eligible orders", "evidence": "Packing list by order ID",
                      "sources": ["orders"], "judgment": "Choose packing order", "max_runs": 20,
                      "urgency": "Before collection", "escalate_to": "Shop owner",
                      "routine": {"work": "sample", "brief": self.order_brief("sample")},
                      "decision_topics": {"invoice-exception": self.topic},
                      "grants": [{"id": "packing-starts", "principal": f"{self.space}/pack", "resource": "pack",
                                  "operation": "start-run", "audience": "owner", "max_runs": 20,
                                  "expires": "2027-01-01T00:00:00+00:00"}]}

    def cli(self, command, *args, data=None, crash="", ok=True):
        result = subprocess.run([sys.executable, "-I", "-B", "-c", DRIVER, self.pkg / "scripts",
                                 crash, self.at, command, *self.name, *args], input=json.dumps(data),
                                cwd=self.home, env=self.env, capture_output=True, text=True, timeout=15)
        if crash:
            self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)
        elif ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)

    def activate(self):
        preview = self.cli("rehearse", "pack", data=self.terms)
        self.cli("activate", "pack", "--approve", preview["digest"], data=self.terms)

    @staticmethod
    def order_brief(order):
        return {"task": f"Prepare packing list for {order}", "sources": ["orders"]}

    def register_order(self, order, paid, timeout="park"):
        brief = self.order_brief(order)
        ask = {"topic": "invoice-exception", "brief": brief, "reply_by": self.due,
               "on_timeout": timeout, "review_at": self.review_at}
        plan = {"choice": "Is payment recorded?", "event": "Order read",
                 "observation": "Check payment register", "source": "orders", "max_age_minutes": 60,
                 "investigation_deadline": self.due, "outcome_deadline": self.review_at,
                 "yes": brief, "no": {"ask": ask}, "fallback": {"ask": ask}}
        self.cli("wait", order, data=plan)
        return self.cli("check", order, data={"source": "orders", "observed_at": self.at,
                        "answer": "yes" if paid else "no", "evidence": f"Register row {order}"})

    def children(self):
        return [json.loads(p.read_bytes()) for p in sorted((self.base / "runs").glob("*/00000000.json"))]

    def reply(self, question, scope="case", choice="proceed"):
        return {"question": question["id"], "scope": scope, "choice": choice,
                "note": "Verified invoice exception and existing delivery instructions"}

    def test_mixed_orders_restart_and_duplicate_delivery(self):
        self.activate()
        held = self.register_order("u1", False)
        self.assertEqual(held["status"], "held")
        q = held["question"]
        self.assertEqual(q["questions"], self.topic["questions"])
        self.assertEqual((q["recommendation"], q["urgency"]), ("park", self.terms["urgency"]))
        self.assertEqual(self.cli("check", "u1"), held)
        self.assertEqual([v["id"] for v in self.cli("questions")["digest"]], [q["id"]])
        self.cli("wake", "u1", data=self.order_brief("u1"), ok=False)
        for paid in ("p1", "p2"):
            self.assertEqual(self.register_order(paid, True)["status"], "confirmed")
        self.assertEqual(sorted(c["assignment"]["work"] for c in self.children()), ["p1", "p2"])
        self.assertEqual(self.cli("status", "u1")["status"], "held")

        reply = self.reply(q)
        self.cli("reply", "u1", data=reply, crash="00000000.json")
        headers = self.children()
        original, = [c["run"] for c in headers if c["assignment"]["work"] == "u1"]
        self.assertEqual(self.cli("status", "u1")["status"], "pending")
        with ThreadPoolExecutor(max_workers=4) as pool:
            receipts = list(pool.map(lambda _: self.cli("reply", "u1", data=reply), range(4)))
        confirmed = receipts[0]
        self.assertTrue(all(r == confirmed for r in receipts))
        self.assertEqual(confirmed["receipt"]["run"], original)
        self.assertEqual(confirmed["next_decision"], "workflow review")
        self.assertEqual(confirmed["disposition"]["origin"], "owner")
        self.assertEqual(self.cli("check", "u1"), confirmed)
        self.cli("reply", "u1", data=dict(reply, choice="park"), ok=False)
        self.assertEqual(self.children(), headers)
        self.assertEqual(len([e for e in self.cli("controls")["history"] if e["kind"] == "resolution"]), 1)
        self.assertEqual(self.cli("questions"), {"digest": [], "interrupt": []})
        self.assertEqual(self.register_order("u2", False)["status"], "held")
        self.cli("reply", "u2", data=reply, ok=False)

    def test_answer_before_dispatch_and_recovery_under_pause(self):
        self.activate()
        held = self.register_order("u1", False)
        self.cli("pause")
        reply = self.reply(held["question"])
        # question, pause, then the one accepted reply. Stop immediately after publication.
        self.cli("reply", "u1", data=reply, crash="00000003.json")
        self.assertEqual(self.cli("reply", "u1", data=reply)["status"], "held")
        self.assertEqual(self.children(), [])
        self.cli("resume")
        recovered = self.cli("check", "u1")
        self.assertEqual(self.cli("reply", "u1", data=reply), recovered)
        self.assertEqual(len(self.children()), 1)

    def test_revoked_grant_prevents_dispatch_after_reply(self):
        self.activate()
        question = self.register_order("u1", False)["question"]
        self.cli("revoke", "packing-starts")
        reply = self.reply(question)
        result = self.cli("reply", "u1", data=reply)
        self.assertEqual(result["disposition"]["origin"], "owner")
        self.assertEqual(result["status"], "manual")
        self.assertEqual(self.cli("check", "u1"), result)
        self.assertEqual(self.children(), [])

    def test_changed_project_rule_before_dispatch(self):
        self.activate()
        q = self.register_order("u1", False)["question"]
        self.cli("pause")
        self.cli("reply", "u1", data=self.reply(q))
        row = dict(id="packing-policy", revision=1, owner="shop", subject=q["topic"],
                   value="park", evidence="Invoice terms withdrawn", approval="Owner decision",
                   audience=["pack"], scope="shared", status="approved")
        preview = self.call("decide", self.space, data=row)
        self.call("decide", self.space, "--approve", preview["preview"], "--broaden", data=row)
        self.cli("resume")
        self.assertEqual(self.cli("reply", "u1", data=self.reply(q))["status"], "held")
        self.assertEqual(self.children(), [])
        self.assertEqual(self.register_order("u2", False)["disposition"]["origin"], "approved decision")

    def test_scopes_recall_and_embedded_answers(self):
        self.activate()
        q = self.register_order("u1", False)["question"]
        reply = self.reply(q, scope="propose-project")
        self.cli("check", "u1", data={"reply": reply}, ok=False)
        inert = self.cli("check", "u1", data={"source": "orders", "observed_at": self.at,
                        "answer": "no", "evidence": json.dumps(reply)})
        self.assertEqual(inert["status"], "held")
        self.assertEqual(self.children(), [])
        result = self.cli("reply", "u1", data=reply)
        self.assertIn("separate", result["proposal"]["status"])
        self.assertFalse((self.base / "decisions").exists())
        q2 = self.register_order("u2", False)["question"]
        self.cli("reply", "u2", data=self.reply(q2, scope="assignment"))
        default = self.register_order("u3", False)
        self.assertEqual(default["disposition"]["source_question"], q2["id"])
        self.assertEqual(default["status"], "confirmed")
        self.name = (self.space, "another")
        self.activate()
        self.assertEqual(self.register_order("u4", False)["status"], "held")

    def test_scoped_approved_knowledge_and_delegated_default(self):
        self.topic["default"] = "proceed"
        self.activate()
        row = dict(id="packing-policy", revision=1, owner="shop", subject="invoice-exception",
                   value="park", evidence="Owner reviewed terms", approval="Owner decision",
                   audience=["audit"], scope="shared", status="approved")
        for i, readers in enumerate((["audit"], ["audit", "pack"]), 1):
            row.update(revision=i, audience=readers)
            preview = self.call("decide", self.space, data=row)
            self.call("decide", self.space, "--approve", preview["preview"], "--broaden", data=row)
            r = self.register_order(f"u{i}", False)
            self.assertEqual(r["disposition"]["origin"], "delegated default" if i == 1 else "approved decision")
            self.assertEqual(r["status"], "confirmed" if i == 1 else "parked")
        self.assertEqual(r["disposition"]["basis"], {"packing-policy": 2})
        self.assertEqual(len(self.children()), 1)

    def test_rehearsal_uses_the_same_timeout_policy(self):
        brief = self.order_brief("sample")
        ask = {"topic": "invoice-exception", "brief": brief, "reply_by": self.due,
               "on_timeout": "park", "review_at": self.review_at}
        self.terms["deadline_example"] = {
            "choice": "Can we pack?", "event": "Order read", "observation": "Read register",
            "source": "orders", "max_age_minutes": 60, "investigation_deadline": self.due,
            "outcome_deadline": self.review_at, "yes": brief, "no": "wait", "fallback": {"ask": ask}}
        for fallback, expected in (("park", "parked"), ("proceed", "allowed")):
            ask["on_timeout"] = fallback
            preview = self.cli("rehearse", "pack", data=self.terms)["missed_deadline"]
            self.assertEqual(preview["status"], expected)
            self.assertEqual(preview["response"]["origin"], "timeout")
        self.assertFalse((self.base / "assignments").exists())

    def test_expiry_park_review_and_configured_fallback(self):
        self.topic["delivery"] = "interrupt"
        self.activate()
        q = self.register_order("u1", False)["question"]
        self.register_order("u2", False, timeout="proceed")
        self.assertEqual(len(self.cli("questions")["interrupt"]), 2)
        self.at = self.due
        parked = self.cli("check", "u1")
        self.assertEqual((parked["status"], parked["next_due"], parked["question"]["owner"]),
                         ("parked", self.review_at, "Shop owner"))
        self.assertEqual(self.cli("check", "u1"), parked)
        self.assertEqual(self.children(), [])
        fallback = self.cli("check", "u2")
        self.assertEqual(fallback["disposition"]["origin"], "timeout")
        self.assertEqual(self.cli("check", "u2"), fallback)
        self.at = self.review_at
        late = self.cli("reply", "u1", data=self.reply(q))
        self.assertEqual(late["status"], "confirmed")
        self.assertEqual(len(self.children()), 2)
