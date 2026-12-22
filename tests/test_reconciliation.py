"""Exercise the four findings independently of dispatch and record storage."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/rigger/scripts"))
from reconciliation import reconcile, validate_result


def assessment(worker, position="hold", **details):
    result = dict(position=position, recommendation="I recommend " + position,
                  evidence=["Checked " + worker], uncertainty="Ad unavailable")
    result.update(details)
    return dict(status="returned", worker=worker, isolated=True, result=result)


class ReconciliationTest(unittest.TestCase):
    def test_shared_reasons_for_a_hold_are_distinct_from_dissent_about_the_hold(self):
        jobs = {"safety": assessment("alex", evidence=["Inspection incomplete"],
                                     conditions={"inspection": {"value": "complete", "verifier": "Safety"}}),
                "logistics": assessment("bea", evidence=["No vehicle today"])}
        review = reconcile(jobs)
        self.assertEqual(review["finding"], "conditional-agreement")
        self.assertEqual(review["objections"], {})
        self.assertEqual(review["assessments"]["logistics"]["result"]["evidence"], ["No vehicle today"])
        jobs["logistics"]["result"]["objections"] = ["Postponement violates the contract"]
        self.assertEqual(reconcile(jobs)["finding"], "unresolved-disagreement")

    def test_same_option_and_no_missing_required_coverage(self):
        jobs = {"page": assessment("alex"), "checkout": assessment("bea"),
                "extra": {"status": "declined", "advisory": True}}
        original = deepcopy(jobs)
        review = reconcile(jobs)
        self.assertEqual(review["finding"], "agreement")
        self.assertEqual(review["positions"], {"hold": ["checkout", "page"]})
        self.assertEqual(review["independent_workers"], ["alex", "bea"])
        self.assertEqual(review["assessments"]["page"]["result"], jobs["page"]["result"])
        self.assertEqual(review, reconcile(dict(reversed(list(jobs.items())))))
        self.assertEqual(jobs, original)

    def test_conditions_preserve_each_verifier_and_conflicting_values(self):
        jobs = {"page": assessment("alex", conditions={
                    "price": {"value": "29.99", "verifier": "Web"}}),
                "billing": assessment("bea", conditions={
                    "price": {"value": "29.99", "verifier": "Payments"},
                    "period": {"value": "monthly", "verifier": "Payments"}})}
        review = reconcile(jobs)
        self.assertEqual(review["finding"], "conditional-agreement")
        self.assertEqual(review["conditions"]["price"]["page"]["verifier"], "Web")
        self.assertEqual(review["conditions"]["price"]["billing"]["verifier"], "Payments")
        jobs["billing"]["result"]["conditions"]["price"]["value"] = "19"
        revised = reconcile(jobs)
        self.assertEqual(revised["finding"], "unresolved-disagreement")
        self.assertEqual(revised["conflicts"], ["price"])
        self.assertEqual(review["conditions"]["price"]["billing"]["value"], "29.99")

    def test_a_majority_cannot_erase_dissent_or_an_unresolved_objection(self):
        jobs = {"page": assessment("alex"), "billing": assessment("bea"),
                "terms": dict(assessment("cam", "ship"), advisory=True)}
        review = reconcile(jobs)
        self.assertEqual(review["finding"], "unresolved-disagreement")
        self.assertEqual(review["positions"]["ship"], ["terms"])
        jobs["terms"] = assessment("cam", objections=["Timing conflicts with the contract"])
        review = reconcile(jobs)
        self.assertEqual(review["finding"], "unresolved-disagreement")
        self.assertEqual(review["objections"], {"terms": ["Timing conflicts with the contract"]})

    def test_missing_coverage_preserves_material_dissent_and_ignores_stale_returns(self):
        for status in ("planned", "assigned", "unavailable", "declined", "blocked", "stale"):
            with self.subTest(status=status):
                jobs = {"page": assessment("alex"), "billing": assessment("bea", "ship"),
                        "terms": dict(assessment("cam", "retired"), status=status)}
                review = reconcile(jobs)
                self.assertEqual(review["finding"], "insufficient-participation")
                self.assertEqual(review["missing"], ["terms"])
                self.assertEqual(review["positions"], {"hold": ["page"], "ship": ["billing"]})
                self.assertNotIn("terms", review["assessments"])

    def test_isolation_needs_distinct_actual_workers_and_required_independence(self):
        pair = {"page": assessment("alex"), "billing": assessment("bea")}
        for jobs in ({}, {"page": pair["page"]}, dict(pair, billing=assessment("alex")),
                     dict(pair, billing=dict(pair["billing"], isolated=False))):
            self.assertEqual(reconcile(jobs)["finding"], "insufficient-participation")
        pair["terms"] = dict(assessment("cam"), independent=True, isolated=False)
        self.assertEqual(reconcile(pair)["missing"], ["terms"])
        self.assertEqual(reconcile(pair)["finding"], "insufficient-participation")
        pair["terms"] = dict(assessment("alex"), independent=True)
        self.assertEqual(reconcile(pair)["missing"], ["terms"])
        self.assertEqual(reconcile(pair)["finding"], "insufficient-participation")

    def test_required_specialist_cannot_take_another_job_through_a_second_worker(self):
        jobs = {"one": dict(assessment("worker-a"), specialist="alex", independent=True),
                "two": dict(assessment("worker-b"), specialist="alex"),
                "three": dict(assessment("worker-c"), specialist="bea")}
        self.assertEqual(reconcile(jobs)["missing"], ["one"])
        self.assertEqual(reconcile(jobs)["finding"], "insufficient-participation")

    def test_invalid_assessment_cannot_serve_as_a_return(self):
        good = assessment("alex")
        for change in [dict(position="Order now"), dict(recommendation=" "), dict(uncertainty=None),
                       dict(evidence=[]), dict(evidence=[""]), dict(evidence="Proof"),
                       dict(objections=[False]), dict(conditions={"price": {"value": "19"}}),
                       dict(conditions={"price": {"value": "", "verifier": "Lead"}}),
                       dict(conditions={"unknown field": {}}), dict(approved=True)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_result(dict(good["result"], **change))
        for change in [dict(worker=" "), dict(isolated=1), dict(result=[]),
                       dict(advisory="yes"), dict(independent=1)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                reconcile({"page": dict(good, **change)})
