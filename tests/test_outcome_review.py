"""Exercise run-close and daily review through independent installed CLI processes."""
from datetime import datetime, timedelta, timezone
import json
import subprocess
import sys
from pathlib import Path

from test_workspace import WorkspaceCase


class OutcomeReviewCase(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.now = datetime.now(timezone.utc)
        self.cutoff = self.now.replace(hour=23, minute=59, second=59, microsecond=999999)
        # Approved offline reader exports. The missing checkout stream deliberately has no file.
        exports = {"search": {"organic_visits": [1400, 1800]}, "processor": {"paid_orders": [12, 12]},
                   "logs": {"checkout_requests": 51, "errors": 0, "stage_events": 0},
                   "tools": {"local_counter": True, "hosted_monitor": True, "checkout_instrumented": False}}
        self.sources = [*exports, "checkout"]
        self.spec = {"name": "Store", "factories": {"store": {"owner": "Shop owner"}},
                     "resources": {}, "workflows": {
                         "growth": {"factory": "store", "purpose": "Measure purchase outcomes",
                                    "uses": {s: {"access": "read", "checks": ["verify"]} for s in self.sources},
                                    "handoffs": {"ops": "Public next action"}},
                         "ops": {"factory": "store", "purpose": "Follow up on a reviewed action"}}}
        for key in self.sources:
            path = self.home / (key + ".json")
            self.spec["resources"][key] = {"reference": str(path), "revision": "1"}
            if key in exports:
                path.write_text(json.dumps(exports[key]))
        self.create(self.spec)
        self.env["PATH"] = ""

    def investigate(self, revision="1", run=None):
        if run is None:
            run = self.call("start", self.space, "--workflow", "growth",
                            data={"task": "Explain checkout conversion", "sources": self.sources})["run"]
        readings = []
        for key in self.sources:
            path = Path(self.spec["resources"][key]["reference"])
            evidence = path.read_text() if path.exists() else "No approved checkout stage export"
            readings.append(dict(question="What does this source establish?", source=key, reader="local export reader",
                                 scope="Aggregate counts only", freshness={"revision": revision, "required": revision},
                                 conflict="Reconcile conflicting counts with owner", state="observed" if path.exists() else "unavailable",
                                 evidence=evidence))
        self.call("bind", run, 1, data={"as_of": self.now.isoformat(), "bindings": readings})
        self.call("save", run, 2, "draft", data="Private draft. Check checkout instrumentation.")
        self.call("save", run, 3, "reviewed", data={"summary": "All workflow checks passed",
                  "checks": {s: {"verify": "Reader checked availability and counts"} for s in self.sources}})
        return run

    def packet(self):
        trial = dict(name="Checkout stage counter", requires=["tools", "logs"], if_yes="Fix checkout validation",
                     if_no="Review pricing with strategy", cost_cents=300, removal_cents=100,
                     exposure="Anonymous stage counts, no buyer IDs")
        return dict(predicted_effect="Organic visits convert to more paid orders", progress="flat",
                    observed={"source": "processor", "finding": "12 paid orders in both cohorts"},
                    gap=None, owner=None, due=(self.now - timedelta(hours=2)).isoformat(),
                    next_decision="Fix checkout validation or review pricing?", cost_cents=120,
                    diagnostics=[dict(trial, name="Repeat SEO report", cost_cents=0, if_yes=trial["if_no"]),
                                 dict(trial, name="Read missing stage stream", requires=["checkout"], cost_cents=0),
                                 dict(trial, name="Hosted monitor", cost_cents=2900, removal_cents=800),
                                 trial],
                    practice=dict(name="Review anonymous stage counts", predicted_effect="Distinguish checkout failure from abandonment",
                                  trial="Compare seven daily cohorts against processor totals",
                                  trial_until=(self.now + timedelta(days=7)).isoformat(), retire_if="No decision changes after seven cohorts"))

    def close(self, run, outcome, ok=True, summary="Private retrospective"):
        return self.call("save", run, 4, "learning", "--reader", "growth", "--outcome",
                         data={"summary": summary, "outcome": outcome}, ok=ok)

    def daily(self, reader="growth", at=None):
        return self.call("daily", self.space, "--reader", reader, "--as-of", (at or self.cutoff).isoformat())

    def snapshot(self):
        return {str(p.relative_to(self.base)): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
                for p in self.base.rglob("*")}

class OutcomeReviewTest(OutcomeReviewCase):
    def test_checkout_blind_spot_on_successful_runs_and_quiet_day(self):
        keys = [self.investigate() for _ in range(2)]
        self.close(keys[0], self.packet())
        unknown = dict(self.packet(), observed=None, progress="unknown", gap="Buyer abandonment stage is unknown",
                       cost_cents=None, owner="Checkout lead")
        self.close(keys[1], unknown)
        for key in keys:
            self.assertEqual(self.call("resume", key)["next"], [])
            self.assertEqual(self.call("handoff", key, "ops", data=self.brief), self.call("handoff", key, "ops", data=self.brief))
        before = self.snapshot()
        report = self.daily()
        self.assertEqual(report, self.daily())
        self.assertEqual(set(report["activity_without_observed_progress"]), set(keys))
        self.assertEqual((report["known_cost_cents"], report["cost_unknown"]), (120, [keys[1]]))
        edge = [{"from": "growth", "to": "ops", "deliveries": 2}]
        self.assertEqual(report["repeated_handoffs"], edge)
        visible = {r["run"]: r for r in report["open_gaps"]}
        flat, missing = visible[keys[0]], visible[keys[1]]
        self.assertEqual(flat["progress"], "flat")
        self.assertEqual(flat["gap"], "Missing current evidence: checkout")
        self.assertTrue(flat["overdue"] and flat["unowned"])
        self.assertEqual(flat["next_decision"], "Fix checkout validation or review pricing?")
        self.assertIsNone(missing["observed"])
        self.assertFalse(missing["unowned"])
        checks = {c["source"]: c for c in flat["source_checks"]}
        self.assertEqual(json.loads(checks["search"]["evidence"])["organic_visits"], [1400, 1800])
        self.assertEqual(json.loads(checks["processor"]["evidence"])["paid_orders"], [12, 12])
        self.assertEqual(json.loads(checks["logs"]["evidence"])["stage_events"], 0)
        self.assertFalse(json.loads(checks["tools"]["evidence"])["checkout_instrumented"])
        self.assertEqual(checks["checkout"]["use"], "gap")
        recommended = flat["recommended_diagnostic"]
        self.assertEqual((recommended["name"], recommended["cost_cents"], recommended["removal_cents"]),
                         ("Checkout stage counter", 300, 100))
        self.assertIn("no buyer IDs", recommended["exposure"])
        self.assertEqual(flat["practice"], dict(self.packet()["practice"], status="proposed"))
        tomorrow = self.daily(at=self.cutoff + timedelta(days=1))
        self.assertEqual(tomorrow["activity"], [])
        self.assertEqual(tomorrow["open_gaps"], report["open_gaps"])
        self.assertEqual(tomorrow, self.daily(at=self.cutoff + timedelta(days=1)))
        ops = self.daily("ops")
        self.assertEqual(ops["open_gaps"], [])
        self.assertEqual(ops["repeated_handoffs"], edge)
        for secret in (*keys, "Private draft", "Buyer abandonment", "paid_orders"):
            self.assertNotIn(secret, json.dumps(ops))
        self.assertEqual(before, self.snapshot())
        self.assertEqual(self.call("structure", self.space)["revision"], 1)
        self.assertEqual(self.call("recall", self.space, "growth")["decisions"], [])
        # Learning still requires its ordinary explicit preview, audience and approval.
        row = dict(id="stage-trial", revision=1, owner="store", subject="checkout-practice",
                   value=flat["practice"]["trial"], audience=["growth"], scope="shared",
                   evidence="Checkout review", approval="Owner authorizes bounded trial", status="approved")
        preview = self.call("decide", self.space, data=row)
        self.call("decide", self.space, "--approve", preview["preview"], data=row, ok=False)
        self.call("decide", self.space, "--approve", preview["preview"], "--broaden", data=row)
        self.assertEqual(len(self.call("recall", self.space, "growth")["decisions"]), 1)
        self.assertEqual(self.call("recall", self.space, "ops")["decisions"], [])

    def test_unknown_legacy_closes_and_cited_resolution(self):
        old = self.investigate()
        self.call("save", old, 4, "learning", data="Run succeeded")
        self.assertEqual(self.daily()["open_gaps"][0]["progress"], "unknown")
        # Simulate a pre-30 terminal checkpoint without outcome or timestamp.
        path = self.base / "runs" / old.split("/")[1] / "00000004.json"
        record = json.loads(path.read_bytes())
        record.pop("closed_at")
        record.pop("outcome")
        path.write_text(json.dumps(record))
        self.assertEqual(self.daily()["open_gaps"][0]["run"], old)
        new = self.investigate()
        denied = self.start("ops")["run"]
        self.review(denied)
        self.call("save", denied, 4, "learning", data="Private ops result")
        packet = dict(self.packet(), resolves=[denied])
        self.close(new, packet, ok=False)
        packet["resolves"] = [old]
        self.close(new, packet)
        self.assertEqual([r["run"] for r in self.daily()["open_gaps"]], [new])
        self.spec["resources"]["processor"]["reference"] = "Different processor account"
        self.call("revise", self.space, 1, data=self.spec)
        self.assertNotIn(old, json.dumps(self.daily()))
        self.assertNotIn(new, json.dumps(self.daily()))

    def test_gap_requires_new_evidence_and_historical_review_survives_resolution(self):
        old = self.investigate()
        self.close(old, self.packet())
        cutoff = datetime.now(timezone.utc)
        unrelated = self.investigate()
        self.close(unrelated, dict(self.packet(), resolves=[old]), ok=False)
        (self.home / "checkout.json").write_text('{"validation_failures": 8}')
        new = self.investigate()
        result = dict(self.packet(), resolves=[old], observed={"source": "checkout", "finding": "8 validation failures"},
                      next_decision="Repair validation", gap=None)
        del result["diagnostics"]
        self.close(new, result)
        self.assertEqual(self.daily()["open_gaps"], [])
        self.assertEqual([g["run"] for g in self.daily(at=cutoff)["open_gaps"]], [old])
        self.assertEqual(self.daily()["closed"][-1]["progress"], "flat")

    def test_practice_reuses_existing_structural_approval(self):
        self.spec["specialists"] = {"peer": "Existing peer review"}
        self.call("revise", self.space, 1, data=self.spec)
        runs = []
        for practice, review in (("monitoring", "paired"), ("publishing", "solo")) * 2:
            run = self.investigate()
            note = "Trial observation.\nRigger observation " + json.dumps({"practice": practice, "review": review})
            self.close(run, self.packet(), summary=note)
            runs.append(run)
        self.daily()
        request = dict(runs=runs, focus="monitoring", name="peer")
        proposal = self.call("preview", self.space, script="retrospective", data=request)
        self.assertEqual(proposal["suggestion"], "skill")
        self.call("apply", self.space, "unapproved", script="retrospective", data=request, ok=False)
        self.assertEqual(self.call("structure", self.space)["revision"], 2)
        self.call("apply", self.space, proposal["digest"], script="retrospective", data=request)
        flow = self.call("structure", self.space)["definition"]["workflows"]["growth"]
        self.assertEqual(flow["specialists"], ["peer"])

    def test_scoped_review_with_revocation_and_without_external_services(self):
        decision = dict(id="cohort", revision=1, owner="store", subject="growth-cohort", value="Order cohort",
                        audience=["growth"], scope="shared", evidence="Reader permission", approval="Owner approved",
                        status="approved")
        def approve():
            digest = self.call("decide", self.space, data=decision)["preview"]
            self.call("decide", self.space, "--approve", digest, "--broaden", data=decision)
        approve()
        key = self.investigate()
        self.close(key, self.packet())
        # This host can neither invoke a model process nor reach a remote model or write a cache.
        driver = """
import os, runpy, sys
path = sys.argv.pop(1)
def audit(event, args):
    if event.startswith(('socket.', 'subprocess.')) or event in ('os.system', 'os.mkdir', 'os.link', 'os.rename', 'os.remove'):
        raise RuntimeError(event)
    if event == 'open' and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
        raise RuntimeError('write')
sys.addaudithook(audit)
runpy.run_path(path, run_name='__main__')
"""
        cmd = [sys.executable, "-I", "-B", "-c", driver, self.pkg / "scripts/workspace.py", "daily", self.space,
               "--reader", "growth", "--as-of", self.cutoff.isoformat()]
        output = subprocess.check_output(cmd, env=self.env, cwd=self.home)
        self.assertEqual(output, subprocess.check_output(cmd, env=self.env, cwd=self.home))
        self.assertEqual(json.loads(output)["open_gaps"][0]["run"], key)
        decision.update(revision=2, status="revoked")
        approve()
        digest = self.daily()
        self.assertNotIn(key, json.dumps(digest))
        self.assertEqual((digest["known_cost_cents"], digest["activity"]), (0, []))

    def test_evidence_and_practice_requirements(self):
        wrong = self.investigate(revision="wrong")
        self.close(wrong, self.packet(), ok=False)
        run = self.investigate()
        for source in ("unapproved", "checkout"):
            self.close(run, dict(self.packet(), observed={"source": source, "finding": "All fine"}), ok=False)
        for missing in ("trial", "predicted_effect", "retire_if"):
            practice = self.packet()["practice"]
            del practice[missing]
            self.close(run, dict(self.packet(), practice=practice), ok=False)
        packet = self.packet()
        packet["diagnostics"] = [packet["diagnostics"][0]]
        self.close(run, packet)
        self.assertIsNone(self.daily()["closed"][0]["recommended_diagnostic"])
