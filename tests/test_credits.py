"""Installed sandbox exercises. All account and case records are synthetic."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import subprocess
import sys

from test_workspace import WorkspaceCase


DRIVER = """
from datetime import datetime
import sys, json
sys.path.insert(0, sys.argv.pop(1))
import assignment, credit_executor, investigation
fault = sys.argv.pop(1)
if fault == 'timeout':
    consume = credit_executor.consume
    def lose_response(*args):
        consume(*args)
        raise TimeoutError()
    credit_executor.consume = lose_response
elif fault == 'unsupported':
    credit_executor.supports = lambda item: False
else:
    investigation.now = lambda: datetime.fromisoformat(fault)
print(json.dumps(assignment.main()))
"""


class CreditTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        self.simple["factories"]["other"] = {"owner": "Other"}
        self.simple["specialists"] = {"cfo": "CFO persona"}
        self.simple["resources"] = {"support": {"reference": "Owner verified tickets", "revision": "1"}}
        for role, factory in (("billing", "shop"), ("consult", "other")):
            self.simple["workflows"][role] = dict(factory=factory, purpose="Review recovery", specialists=["cfo"],
                                                    uses={"support": {"access": "read", "checks": ["case"]}})
        self.create(self.simple)
        self.expiry = (datetime.now(timezone.utc) + timedelta(days=50)).isoformat()
        self.grant = dict(id="allowance", operation="sandbox-credit", role="cfo", audience="owner",
                          account="store", source="support", eligibility="verified-service-recovery",
                          case_cents=5000, monthly_cents=50000, timezone="America/New_York",
                          escalate_to="Shop owner", expires=self.expiry)
        self.tokens = {}
        for name in ("billing", "consult"):
            grant = dict(self.grant, principal=self.space + "/" + name, resource=name)
            terms = dict(outcome="Resolve verified cases", evidence="Receipt", sources=["support"], judgment="Credit",
                         max_runs=1, urgency="Today", escalate_to="Owner", grants=[grant],
                         routine={"work": "check", "brief": {"task": "Check case", "sources": ["support"]}})
            preview = self.cmd("rehearse", name, name, data=terms)
            self.cmd("activate", name, name, "--approve", preview["digest"], data=terms)
            self.tokens[name] = self.cmd("appoint-cfo", name, data={"grant": "allowance"})["token"]
        self.cmd("set-capacity", data=dict(unit="usd-cents", period="month", limit=80000,
                 assignments={n: dict(limit=70000, priority=1) for n in self.tokens}))

    def cmd(self, command, *args, data=None, fault=None, ok=True):
        if not fault:
            return self.call(command, self.space, *args, data=data, ok=ok, script="assignment")
        argv = [sys.executable, "-I", "-B", "-c", DRIVER, self.pkg / "scripts", fault, command, self.space, *args]
        return json.loads(subprocess.check_output(argv, input=json.dumps(data), cwd=self.home, env=self.env, text=True))

    def verify(self, case):
        return self.cmd("verify-case", "billing", data=dict(case=case, account="store", customer="buyer-"+case,
                        eligibility="verified-service-recovery", source="support", evidence="verified outage "+case))

    def credit(self, case, amount=3500, work=None, reserve=False, changes=None, name="billing", **kwargs):
        data = dict(account="store", customer="buyer-"+case, case=case, grant="allowance",
                    amount=amount, token=self.tokens["billing"])
        data.update(changes or {})
        args = ["--reserve-only"] if reserve else []
        return self.cmd("credit", name, work or case, *args, data=data, **kwargs)

    def status(self, key, action="credit-status", **kwargs):
        return self.cmd(action, "billing", key, data={"token": self.tokens["billing"]}, **kwargs)

    def test_verified_case_and_role_isolation(self):
        self.credit("issue", ok=False)
        self.verify("issue")
        for changes in (dict(token="CFO"), dict(account="other"), dict(customer="someone"),
                        dict(purpose="service-recovery"), dict(operation="transfer"), dict(role="CFO")):
            self.credit("issue", changes=changes, ok=False)
        self.credit("issue", name="consult", ok=False)
        self.credit("issue", name="consult", changes={"token": self.tokens["consult"]}, ok=False)
        result = self.credit("issue")
        self.assertEqual(result, self.credit("issue"))
        self.assertEqual(result["monthly_remaining_cents"], 46500)
        self.assertEqual(result["receipt"]["customer"], "buyer-issue")
        self.assertEqual(result["receipt"]["revision"], result["revision"])
        self.assertEqual(result["case_remaining_cents"], 1500)
        self.cmd("credit-status", "billing", "issue", data={"token": self.tokens["consult"]}, ok=False)
        self.credit("issue", 4000, ok=False)
        self.assertEqual(self.credit("issue", 1501, work="split")["reason"], "case limit")
        self.assertEqual(self.credit("issue", 1500, work="rest")["case_remaining_cents"], 0)
        self.assertEqual(self.status("issue")["shared"]["settled"], 5000)
        for path in (self.base / "capacity/events").glob("*.json"):
            self.assertNotIn(self.tokens["billing"], path.read_text())
            self.assertNotIn("credential", path.read_text())

    def test_race_for_last_fifty(self):
        for i in range(11):
            case = "case-" + str(i)
            self.verify(case)
            if i < 9:
                result = self.credit(case, 5000)
        self.assertEqual(result["monthly_remaining_cents"], 5000)
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(self.credit, ["case-9", "case-10"]))
        self.assertCountEqual([r["status"] for r in results], ["settled", "deferred"])
        winner = next(r for r in results if r["status"] == "settled")
        loser = next(r for r in results if r["status"] == "deferred")
        self.assertEqual(loser["reason"], "monthly grant limit")
        self.assertEqual(self.credit(winner["case"])["receipt"], winner["receipt"])
        self.assertEqual(self.status(loser["work"])["monthly_remaining_cents"], 1500)
        self.assertEqual(self.status(winner["work"])["shared"]["settled"], 48500)

    def test_timeout_and_controls(self):
        self.verify("lost")
        result = self.credit("lost", fault="timeout")
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(self.credit("lost")["shared"]["reserved"], 3500)
        for case, fault in (("missing", "unsupported"), ("expired", self.expiry)):
            self.verify(case)
            self.assertEqual(self.credit(case, reserve=True)["status"], "reserved")
            self.assertEqual(self.credit(case, fault=fault)["status"], "failed")
        self.cmd("revoke", "billing", "allowance")
        fixed = self.status("lost", "reconcile-credit", fault=self.expiry)
        self.assertEqual(fixed["status"], "settled")
        self.assertEqual(self.status("lost", "reconcile-credit", fault=self.expiry), fixed)
        self.assertEqual(fixed["shared"]["reserved"], 0)
        self.assertEqual(fixed["monthly_remaining_cents"], 50000)

    def test_revoked_or_reappointed_before_effect(self):
        self.verify("rotate")
        self.credit("rotate", reserve=True)
        new_token = self.cmd("appoint-cfo", "billing", data={"grant": "allowance"})["token"]
        self.credit("rotate", ok=False)
        self.tokens["billing"] = new_token
        self.assertIn("appointment changed", self.credit("rotate")["reason"])
        self.verify("stop")
        self.credit("stop", reserve=True)
        self.cmd("revoke", "billing", "allowance")
        self.assertIn("revoked", self.credit("stop")["reason"])
        self.assertEqual(self.cmd("capacity")["shared"]["available"], 80000)

    def test_unverified_executor_receipt_keeps_the_hold(self):
        self.verify("lost")
        result = self.credit("lost", fault="timeout")
        path = self.base / "capacity/billing/store" / (result["operation"] + ".json")
        entry = json.loads(path.read_text())
        path.write_text(json.dumps(dict(entry, signature="unverified")))
        self.status("lost", "reconcile-credit", ok=False)
        self.assertEqual(self.status("lost")["shared"]["reserved"], 3500)
