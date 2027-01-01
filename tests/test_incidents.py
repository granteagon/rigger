"""End-to-end checkout incident replay through the installed assignment and workspace CLIs."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import signal
import subprocess
import sys

from test_assignment_controls import DRIVER
from test_workspace import WorkspaceCase


class IncidentTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.now = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)
        self.spec = {"name": "Store", "factories": {"build": {"owner": "Engineering lead"},
                     "growth": {"owner": "Strategy lead"}}, "resources": {
                         key: {"reference": key, "revision": "1"} for key in ("buyers", "orders")},
                     "workflows": {"engineering": {"factory": "build", "purpose": "Investigate checkout",
                         "uses": {key: {"access": "read", "checks": ["verify"]} for key in ("buyers", "orders")},
                         "handoffs": {"strategy": "Reviewed pricing finding"}},
                         "strategy": {"factory": "growth", "purpose": "Review pricing policy"},
                         "other": {"factory": "growth", "purpose": "Independent work"}}}
        self.create(self.spec)
        self.work = "buyer-cohort-17"
        self.brief = {"task": "Check checkout against approved pricing", "sources": ["buyers"]}
        self.packet = {"task": "Review the minimum team size", "sources": ["Redacted buyer cohort finding"]}
        self.goal = dict(mode="finite", owner="Store owner", signal_source="buyers", source="orders",
                         metric="paid-checkouts", minimum=3, max_age_minutes=60)

    def cli(self, cmd, *args, data=None, ok=True, crash=None):
        result = subprocess.run([sys.executable, "-I", "-B", "-c", DRIVER, self.pkg / "scripts", crash or "",
                                 self.now.isoformat(), cmd, self.space, "conversion", *args], cwd=self.home,
                                env=self.env, input=json.dumps(data), capture_output=True, text=True, timeout=15)
        if crash:
            self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)
        elif ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)

    def activate(self):
        terms = dict(outcome="Restore completed checkouts", evidence="Paid checkouts in orders", goal=self.goal,
                     sources=["buyers", "orders"], judgment="Investigate cited buyer evidence", max_runs=8,
                     urgency="Same day", escalate_to="Store owner", routine={"work": self.work, "brief": self.brief},
                     grants=[dict(id="investigate", principal=f"{self.space}/engineering", resource="engineering",
                                  operation="start-run", audience="owner", max_runs=8, expires="2028-01-01T00:00:00Z")])
        preview = self.cli("rehearse", "engineering", data=terms)
        self.assertEqual(preview["routine"]["status"], "conditional")
        self.cli("activate", "engineering", "--approve", preview["digest"], data=terms)

    def observe(self, work, observed=None, answer="yes"):
        due = (self.now + timedelta(hours=1)).isoformat()
        plan = dict(choice="Is pricing implicated?", event="Buyer report", observation="Verify cited interview",
                    source="buyers", max_age_minutes=60, investigation_deadline=due, outcome_deadline=due,
                    yes=self.brief, no="wait", fallback={"defer": "Insufficient buyer evidence"})
        self.cli("wait", work, data=plan)
        return self.cli("check", work, data=dict(source="buyers", observed_at=(observed or self.now).isoformat(),
                        answer=answer, evidence="Interview 17: minimum seat count stopped purchase"))

    def review(self, key):
        self.call("save", key, 1, "evidence", "--reader", "engineering", data="Private checkout trace matches the policy")
        self.call("save", key, 2, "draft", "--reader", "engineering", data="Private buyer identity")
        review = dict(summary="Engineering verified checkout implements the pricing policy",
                      checks={k: {"verify": "Checked"} for k in ("buyers", "orders")}, deliverable=self.packet)
        self.call("save", key, 3, "reviewed", "--reader", "engineering", "--deliver-to", "other", data=review, ok=False)
        self.call("save", key, 3, "reviewed", "--reader", "engineering", "--deliver-to", "strategy", data=review)

    def action(self, command, reader, **kwargs):
        return self.cli(command, self.work, "--reader", reader, **kwargs)

    def metric(self):
        return dict(source="orders", metric="paid-checkouts", value=3, observed_at=self.now.isoformat(),
                    citation="Orders cohort 18")

    def policy(self, reader, revoked=False):
        row = dict(id="policy", revision=2 if revoked else 1, owner="build", subject="pricing",
                   value="Minimum seat count", evidence="Approved fee table", approval="Owner",
                   audience=[reader], scope="shared", status="revoked" if revoked else "approved")
        digest = self.call("decide", self.space, data=row)["preview"]
        self.call("decide", self.space, "--approve", digest, "--broaden", data=row)

    def test_checkout_from_buyer_evidence_through_owner_and_success(self):
        self.activate()
        self.assertEqual(self.cli("outcome")["status"], "watching")
        self.assertEqual(self.cli("wake", "arbitrary", data=self.brief)["status"], "held")
        self.assertEqual(self.observe("no-evidence", answer="unknown")["status"], "waiting")
        root = self.observe(self.work)["receipt"]["run"]
        self.action("offer", "engineering", ok=False)
        self.review(root)
        self.call("handoff", root, "strategy", data=self.brief, ok=False)
        self.assertEqual(self.call("resume", root, "--reader", "strategy"), {"status": "restricted"})
        source = self.call("resume", root, "--reader", "engineering")
        self.assertIn("matches the policy", source["history"][1]["content"])
        self.assertEqual(source["history"][-1]["step"], "reviewed")
        self.action("accept", "strategy", ok=False)
        offered = self.action("offer", "engineering")
        self.assertEqual(offered, self.action("offer", "engineering"))
        self.assertEqual(offered, {"status": "offered", "responsible_workflow": "engineering", "outcome_owner": "Store owner"})
        self.assertEqual(len(list((self.base / "runs").iterdir())), 1)
        self.action("incoming", "other", ok=False)
        preview = self.action("incoming", "strategy")
        self.assertEqual(preview["brief"], self.packet)
        self.assertNotIn("Private", json.dumps(preview))
        self.action("accept", "other", ok=False)
        self.action("accept", "strategy", crash="00000000.json")
        self.assertEqual(self.cli("outcome"), offered)
        child, = [self.space + "/" + f.name for f in (self.base / "runs").iterdir() if f.name != root.split("/")[1]]
        self.call("resume", child, "--reader", "strategy", ok=False)
        self.assertEqual(self.call("--workflow", "engineering", "--run", root, script="inventory")["handed_off_to"], [])
        with ThreadPoolExecutor(3) as pool:
            receipts = list(pool.map(lambda _: self.action("accept", "strategy"), range(3)))
        self.assertTrue(all(r == receipts[0] for r in receipts))
        self.assertEqual(receipts[0], dict(run=child, status="accepted", outcome_owner="Store owner", responsible_workflow="strategy"))
        self.assertEqual(len(list((self.base / "runs").iterdir())), 2)
        self.assertEqual(sum(e["kind"] == "accept" for e in self.cli("controls")["history"]), 1)
        self.assertEqual(self.call("resume", child), {"status": "restricted"})
        self.assertEqual(self.call("--workflow", "engineering", "--run", root, script="inventory")["handed_off_to"], ["strategy"])
        target = self.call("resume", child, "--reader", "strategy")
        self.assertEqual(target["history"][0]["content"], self.packet)
        self.assertNotIn("Private", json.dumps(target))
        for bad in ({"source": "buyers"}, {"value": 2}, {"metric": "pageviews"}, {"citation": ""}):
            self.cli("settle", self.work, data=dict(self.metric(), **bad), ok=False)
        self.assertEqual(self.cli("outcome")["status"], "accepted")
        closed = self.cli("settle", self.work, data=self.metric())
        self.assertEqual(closed["status"], "closed")
        self.assertEqual(self.cli("settle", self.work, data=self.metric()), closed)
        self.now += timedelta(minutes=1)
        self.assertEqual(self.observe("later")["status"], "held")

    def test_maintenance_recurrence_and_owner_disposition(self):
        self.goal["mode"] = "maintenance"
        self.activate()
        original = self.observe(self.work)["receipt"]["run"]
        self.now += timedelta(minutes=1)
        self.assertEqual(self.cli("settle", self.work, data=self.metric())["status"], "quiet")
        self.assertEqual(self.cli("check", self.work)["receipt"]["run"], original)
        self.assertEqual(self.cli("outcome")["status"], "quiet")
        self.assertEqual(self.observe("older", self.now - timedelta(minutes=1))["status"], "held")
        self.now += timedelta(minutes=1)
        again = self.observe("new")
        self.assertNotEqual(again["receipt"]["run"], original)
        self.assertEqual(self.cli("outcome")["status"], "investigating")
        self.cli("dispose", self.work, data={"reason": "Stale reply"}, ok=False)
        self.assertEqual(self.cli("dispose", "new", data={"reason": "Owner accepts current volume"})["status"], "quiet")

    def test_unrelated_child_cannot_claim_an_incident_or_evade_a_revocation(self):
        self.activate()
        self.review(self.observe(self.work)["receipt"]["run"])
        self.action("offer", "engineering")
        unrelated = self.start("strategy")["run"]
        self.cli("accept", unrelated, "--reader", "strategy", ok=False)
        self.assertEqual(self.call("resume", unrelated, "--reader", "engineering"), {"status": "restricted"})
        self.cli("revoke", "investigate")
        self.action("accept", "strategy", ok=False)
        self.assertEqual(self.cli("outcome")["status"], "offered")
        self.assertEqual(len(list((self.base / "runs").iterdir())), 2)

    def test_plain_incident_close_carries_forecast_and_unknown_into_daily_review(self):
        self.activate()
        key = self.observe(self.work)["receipt"]["run"]
        self.review(key)
        closed = self.call("save", key, 4, "learning", "--reader", "engineering", data="Engineering verified the policy")
        self.assertEqual(closed["outcome"]["predicted_effect"], "Restore completed checkouts")
        self.assertEqual(closed["outcome"]["owner"], "Store owner")
        self.assertEqual(closed["outcome"]["progress"], "unknown")
        report = self.call("daily", self.space, "--reader", "engineering", "--as-of", datetime.now(timezone.utc).isoformat())
        self.assertEqual([r["run"] for r in report["open_gaps"]], [key])
        self.assertEqual(self.cli("outcome")["status"], "investigating")

    def test_finite_owner_closure(self):
        self.activate()
        self.observe(self.work)
        self.cli("dispose", self.work, data={"reason": ""}, ok=False)
        self.assertEqual(self.cli("dispose", self.work, data={"reason": "Owner retired pricing experiment"})["status"], "closed")

    def test_source_revocation_after_acceptance(self):
        self.policy("engineering")
        self.activate()
        key = self.observe(self.work)["receipt"]["run"]
        self.review(key)
        self.action("offer", "engineering")
        child = self.action("accept", "strategy")["run"]
        self.policy("engineering", revoked=True)
        self.call("--workflow", "strategy", "--run", child, script="inventory", ok=False)
        self.call("resume", key, "--reader", "engineering", ok=False)
        self.call("resume", child, "--reader", "strategy", ok=False)
        self.action("incoming", "strategy", ok=False)
        self.assertEqual(self.cli("outcome")["status"], "accepted")

    def test_layout_reader_and_receiver_revocation_before_acceptance(self):
        self.policy("strategy")
        self.activate()
        key = self.observe(self.work)["receipt"]["run"]
        self.review(key)
        self.action("offer", "engineering")
        self.spec["factories"]["growth"]["owner"] = "New strategy lead"
        self.call("revise", self.space, 1, data=self.spec)
        self.action("accept", "strategy", ok=False)
        self.call("resume", key, "--reader", "engineering", ok=False)
        self.spec["factories"]["growth"]["owner"] = "Strategy lead"
        self.call("revise", self.space, 2, data=self.spec)
        self.assertEqual(self.action("incoming", "strategy")["brief"], self.packet)
        self.policy("strategy", revoked=True)
        self.action("accept", "strategy", ok=False)
        self.assertEqual(len(list((self.base / "runs").iterdir())), 1)
        self.assertEqual(self.cli("outcome")["responsible_workflow"], "engineering")
