"""A procurement decision, reviewed by the owner and revisited on a new invoice."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json

from test_outcome_review import OutcomeReviewCase


class EconomicsTest(OutcomeReviewCase):
    def setUp(self):
        super().setUp()
        self.expiry = (self.now + timedelta(days=30)).isoformat()
        self.principal = self.space + "/growth"
        self.brief = dict(task="Diagnose the checkout gap", sources=self.sources)
        self.start = dict(id="diagnose", operation="start-run", principal=self.principal,
                          resource="growth", audience="owner", max_runs=4, expires=self.expiry)
        terms = dict(outcome="Verify checkout completion", evidence="Processor and checkout totals",
                     judgment="Read authorized exports", max_runs=4, urgency="Today", escalate_to="Shop owner",
                     sources=self.sources, grants=[self.start], routine=dict(work="checkout", brief=self.brief))
        digest = self.cmd("rehearse", "growth", data=terms)["digest"]
        self.cmd("activate", "growth", "--approve", digest, data=terms)
        self.call("set-capacity", self.space, script="assignment", data=dict(unit="usd-cents", period="month",
                  limit=20000, assignments={"procurement": dict(limit=12000, priority=1)}))
        self.plan = dict(owner="Pricing lead", review_hours=6, revenue_cents=100000, base_cost_cents=65000,
                         fixed_cents=2000, unit_cents=5, usage=1000, floor_bps=3000,
                         options=["Sample fewer events", "Limit instrumentation to checkout"],
                         evidence=dict(forecast="Monthly processor and cost export", quote="Trial rate card",
                                       usage="Stage counter sample", floor="Owner margin decision"))
        self.invoice = dict(id="bill-1", usage=900, total_cents=6600, evidence="First monthly statement")

    def cmd(self, command, *args, **kwargs):
        return self.call(command, self.space, "procurement", *args, script="assignment", **kwargs)

    def cost(self, command, *args, **kwargs):
        return self.cmd(command, "monitor", *args, **kwargs)

    def resolve(self, row, usage=400, **kwargs):
        return self.cost("decide-cost", data=dict(revision=row["revision"], option=self.plan["options"][0],
                         usage=usage, evidence="Lower observed volume under sampling"), **kwargs)

    def test_margin_hold_reopening_and_reader_scope(self):
        held = self.cost("propose-cost", data=self.plan)
        self.assertEqual(self.cost("propose-cost", data=self.plan), held)
        self.assertEqual(held["status"], "held")
        a = held["assessment"]
        self.assertEqual((a["before_bps"], a["margin_bps"], a["floor_bps"]), (3500, 2800, 3000))
        self.assertEqual((a["fixed_cents"], a["variable_cents"], a["remaining_cents"]), (2000, 5000, 5000))
        self.assertEqual(a["breaches"], ["margin floor"])
        self.assertEqual(self.daily("ops")["strategy_decisions"], [])
        decision, = self.daily()["strategy_decisions"]
        self.assertEqual(decision["owner"], self.plan["owner"])
        self.assertEqual(decision["options"], self.plan["options"])
        self.assertTrue(decision["due"])
        self.assertEqual(self.cost("check-action", "buy-subscription")["status"], "held")
        clear = self.resolve(held)
        self.assertEqual(self.resolve(held), clear)
        self.assertEqual(clear["status"], "cleared")
        self.assertEqual(self.daily()["strategy_decisions"], [])
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: self.cost("invoice", data=self.invoice), range(2)))
        self.assertEqual(results[0], results[1])
        reopened = self.cost("cost-status")
        self.assertEqual(reopened["decision"], held["decision"])
        self.assertEqual(reopened["generation"], 2)
        self.assertEqual(reopened["usage_delta"], 500)
        self.assertEqual(reopened["cost_delta_cents"], 2600)
        self.assertEqual(reopened["assessment"]["variance_cents"], 100)
        self.assertEqual(len(self.daily()["strategy_decisions"]), 1)
        self.cost("invoice", data=dict(self.invoice, usage=1), ok=False)
        self.resolve(held, ok=False)
        self.assertEqual(self.cost("cost-status"), reopened)

    def test_independent_permissions_and_material_changes(self):
        row = self.cost("propose-cost", data=dict(self.plan, usage=300))
        actions = ["buy-subscription", "accept-terms", "collect-telemetry", "deploy-instrumentation", "change-prices"]
        for index, action in enumerate(actions):
            self.assertEqual(self.cost("check-action", action)["status"], "held")
            grant = dict(id="permit-"+str(index), principal=self.principal, resource="growth", operation=action,
                         audience="owner", expires=self.expiry, decision=row["decision"], revision=row["revision"])
            self.cmd("grant", data=grant)
            allowed = self.cost("check-action", action)
            self.assertEqual(allowed["status"], "authorized-preview")
            self.assertFalse(allowed["executed"])
        self.cmd("revoke", "permit-1")
        self.assertEqual(self.cost("check-action", "accept-terms")["status"], "held")
        self.cmd("pause")
        self.assertEqual(self.cost("check-action", "change-prices")["status"], "held")
        self.cmd("resume")
        safe = self.cost("invoice", data=dict(self.invoice, usage=350, total_cents=3750))
        self.assertEqual(safe["status"], "cleared")
        self.assertEqual(self.cost("check-action", "change-prices")["status"], "held")
        self.assertFalse(self.daily()["strategy_decisions"])

    def test_budget_and_evidence(self):
        self.cost("propose-cost", data=dict(self.plan, evidence={}), ok=False)
        request = dict(self.plan, usage=2200, floor_bps=1000)
        held = self.cost("propose-cost", data=request)
        self.assertEqual(held["assessment"]["breaches"], ["procurement budget"])
        self.assertEqual(self.resolve(held, usage=2200)["due"], held["due"])
        self.cost("propose-cost", data=self.plan, ok=False)

    def test_installed_saas_replay(self):
        def host(command, *args, **kwargs):
            return self.call(command, self.space, "procurement", *args, script="assignment_host", **kwargs)

        def export(name):
            return json.loads((self.home / (name + ".json")).read_text())

        host("probe")
        probe, = host("inbox")
        host("activate", "--ack", probe["ack"])
        # The pilot's reader evaluates synthetic source exports without an issue or owner message.
        traffic = export("search")["organic_visits"]
        paid = export("processor")["paid_orders"]
        if traffic[1] > traffic[0] and paid[1] == paid[0] and not export("tools")["checkout_instrumented"]:
            host("enqueue", "checkout", "cohort-1", "--wake", data=self.brief)
        wake = host("tick")
        run = self.investigate(run=wake["confirmed_runs"]["checkout"])
        self.close(run, self.packet())
        gap, = self.daily()["open_gaps"]
        self.assertEqual(gap["recommended_diagnostic"]["name"], "Checkout stage counter")
        monitor = next(d for d in gap["diagnostics"] if d["name"] == "Hosted monitor")
        plan = dict(self.plan, fixed_cents=monitor["cost_cents"])
        held = self.cost("propose-cost", data=plan)
        self.assertEqual(held["status"], "held")
        self.assertEqual(self.cmd("wake", "independent", data=self.brief)["status"], "confirmed")
        clear = self.resolve(held)
        self.assertEqual(self.resolve(held), clear)
        self.assertEqual(clear["status"], "cleared")
        reopened = self.cost("invoice", data=self.invoice)
        self.assertEqual(reopened["status"], "held")
        self.assertEqual(self.resolve(reopened, usage=200)["status"], "cleared")
        self.assertFalse(self.daily()["strategy_decisions"])
        # A new fixture export lets the next review establish the outcome independently.
        (self.home / "checkout.json").write_text('{"validation_failures": 8}')
        host("enqueue", "follow-up", "cohort-2", "--wake", data=self.brief)
        followup = host("tick")
        observed = self.investigate(run=followup["confirmed_runs"]["follow-up"])
        packet = dict(self.packet(), resolves=[run], observed=dict(source="checkout", finding="8 validation failures"),
                      next_decision="Investigate validation failures")
        del packet["diagnostics"]
        self.close(observed, packet)
        self.assertFalse(self.daily()["open_gaps"])
        quiet = host("tick")
        self.assertEqual((quiet["processed"], quiet["driver_calls"]), (0, followup["driver_calls"]))
        host("disable")


class IntegratedReviewTest(OutcomeReviewCase):
    def test_assignment_retains_required_checks_and_maintenance_handoff(self):
        self.spec["workflows"]["growth"]["checks"] = ["funnel"]
        self.call("revise", self.space, 1, data=self.spec)
        self.call("create", self.space, "diagnose", "growth", script="assignment")
        result = self.call("wake", self.space, "diagnose", "one", script="assignment",
                           data=dict(task="Check missing events", sources=["processor"]))
        run = result["run"]
        self.call("save", run, 1, "evidence", data="Twelve paid orders")
        self.call("save", run, 2, "draft", data="Check stage counts")
        review = dict(summary="Missing checkout events",
                      checks={s: {"verify": "Inspected export availability"} for s in self.sources})
        self.call("save", run, 3, "reviewed", data=review, ok=False)
        review["trace"] = dict(skills=[], decisions={}, outcome="held", holds=["checkout"],
                               observations=[dict(check="funnel", result="missing-input")])
        checked = self.call("save", run, 3, "reviewed", "--trace", data=review)
        self.assertEqual(checked["maintenance_review"]["runs"], {"growth": [run]})
        self.call("save", run, 4, "learning", data="Needs a current stage export")
        self.assertEqual(self.daily()["open_gaps"][0]["run"], run)
