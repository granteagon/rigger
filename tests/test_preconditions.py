"""Offline host and installed CLI regressions. No network, generation or paid tools."""
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import Mock, patch

from test_coordination import example
from test_intake import item, message
from test_workspace import WorkspaceCase

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/rigger/scripts"))
import workspace


class PreconditionsTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        home = patch.dict(os.environ, self.env)
        home.start()
        self.addCleanup(home.stop)
        sample = ROOT / "examples/customer-claim"
        self.edit = json.loads((sample / "policy.json").read_bytes())
        self.cases = json.loads((sample / "fixtures.json").read_bytes())
        self.flow = dict(factory="shop", purpose="Prepare lessons", specialists=["product", "content"],
                         preconditions=self.edit["value"], handoffs={"pack": "Approved lesson"})
        self.simple.update(specialists={"product": "product-review", "content": "claim-review"})
        self.simple["workflows"]["lessons"] = self.flow
        self.check = "product-readiness"
        self.delivery = self.request("lesson")
        self.subject = self.delivery["subject"]

    def test_assignments_cannot_skip_a_guard_or_its_handoff(self):
        self.simple["workflows"]["ordinary"] = dict(factory="shop", purpose="Other work")
        self.create(self.simple)
        for route in ("lessons", "pack"):
            for action in ("create", "rehearse"):
                self.assertIn("protected workflows", self.call(action, self.space, "jobs", route,
                              data={}, script="assignment", ok=False))
        self.assertFalse((self.base / "assignments").exists())
        self.call("create", self.space, "jobs", "ordinary", script="assignment")
        self.assertIn("run", self.start("ordinary"))

    def request(self, case):
        subject = self.cases[case]["subject"]
        return dict(task=subject["request"], sources=["guide"], subject=subject)

    def packet(self, case="lesson", run=None):
        args = (run,) if run else (self.space, "--workflow", "lessons")
        result = self.call("premise", *args, data=self.request(case))
        return {self.check: [dict(row, binding=result["bindings"][self.check], observed_at=int(time.time()))
                             for row in self.cases[case]["returns"]]}

    def supply(self, packet, case="lesson"):
        item = self.cases[case]["subject"]["item"]
        folder = self.base / "reviews"
        folder.mkdir(mode=0o700, exist_ok=True)
        folder = folder / "lessons"
        folder.mkdir(mode=0o700, exist_ok=True)
        path = folder / (item + ".json")
        path.write_text(json.dumps(packet))
        path.chmod(0o600)
        return path

    def open_run(self):
        key = self.call("start", self.space, "--workflow", "lessons", data=self.delivery)["run"]
        self.call("save", key, 1, "evidence", data="guide checked")
        return key

    def produce(self, brief, spies):
        for step, action in spies.items():
            result = workspace.perform(self.space, step, brief, action, workflow="lessons")
            if result["outcome"] != "READY":
                break
        return result

    def test_project_reminder_and_intake_claim_do_not_clear_a_protected_action(self):
        self.create(self.simple)
        self.call("set", "project", script="activation")
        event = dict(hook_event_name="UserPromptSubmit", cwd=str(self.home),
                     session_id="fresh", prompt="Draft both requested lessons")
        reminder = self.call("hook", "codex", data=event, script="activation")
        self.assertIn("Project mode", reminder["hookSpecificOutput"]["additionalContext"])
        scope = self.space + ":lessons"
        other = self.request("roundup")
        brief = message("batch", lesson=item(self.delivery["task"]), roundup=item(other["task"]))
        captured = self.call(scope, "capture", 0, data=brief, script="intake")
        self.assertCountEqual(captured["ready"], ["lesson", "roundup"])
        self.call(scope, "advance", 1, script="intake",
                  data=dict(op="claim", key="roundup", evidence="Received request"))
        assign = Mock()
        self.assertEqual(self.produce(other, {"assign": assign})["outcome"], "UNVERIFIED")
        assign.assert_not_called()
        self.supply(self.packet())
        self.assertEqual(self.produce(self.delivery, {"assign": assign})["outcome"], "READY")
        assign.assert_called_once_with()
        # A fresh worker must still check the original item against its own evidence.
        failure = self.call("guard", self.space, "execute", "--workflow", "lessons", data=other, ok=False)
        self.assertEqual(json.loads(failure)["outcome"], "UNVERIFIED")
        self.assertFalse(list((self.base / "runs").iterdir()))

    def test_mixed_batch_one_hold_and_no_expenditure_then_supported_item(self):
        self.create(self.simple)
        self.supply(self.packet("roundup"), "roundup")
        self.supply(self.packet())
        before = {p for p in self.base.rglob("*") if p.is_file()}
        spies = {step: Mock() for step in ("assign", "script", "draft", "queue", "execute", "provider")}
        for _ in range(2):
            result = self.produce(self.request("roundup"), spies)
            self.assertEqual(result["outcome"], "PRODUCT GAP")
            for spy in spies.values():
                spy.assert_not_called()
        receipt, = {p for p in self.base.rglob("*") if p.is_file()} - before
        hold = json.loads(receipt.read_bytes())
        self.assertEqual(hold["check"], self.check)
        self.assertIn("Three local", hold["evidence"][0]["returns"][0]["evidence"][0])
        self.assertIn("API-based skill or prioritize shipping MCP", hold["decision"])
        self.assertFalse(list((self.base / "runs").iterdir()))
        self.assertEqual(self.produce(self.delivery, spies)["outcome"], "READY")
        for spy in spies.values():
            spy.assert_called_once_with()

    def test_intent_and_changes_cannot_reuse_a_return(self):
        self.create(self.simple)
        packet = self.packet()
        self.supply(packet)
        action = Mock()
        for field, new in dict(promise="Qualify this as a local mock", revision="v3", item="other",
                               scope="build-tutorial", request="Build a substitute").items():
            changed = dict(self.delivery, subject=dict(self.subject, **{field: new}))
            self.assertEqual(self.produce(changed, {"prototype": action})["outcome"], "UNVERIFIED")
        self.subject["intent"] = "discover"
        self.supply(self.packet())
        self.assertEqual(self.produce(self.delivery, {"draft": action})["outcome"], "REVISE")
        self.subject["intent"] = "produce"
        self.create(self.simple)
        self.supply(packet)
        self.assertEqual(self.produce(self.delivery, {"provider": action})["outcome"], "UNVERIFIED")
        action.assert_not_called()

    def test_missing_errors_conflict_and_either_reviewer_can_stop(self):
        self.create(self.simple)
        packet = self.packet()
        product, content = packet[self.check]
        action = Mock()
        for bad in [None, {}, {self.check: [product]}, {self.check: [content, content]},
                    {self.check: [product, dict(content, worker=product["worker"])]},
                    {self.check: [product, dict(content, isolated=False)]},
                    {self.check: [product, dict(content, observed_at=1)]},
                    {self.check: [product, dict(content, observed_at=int(time.time()) + 999)]},
                    {self.check: [product, dict(content, evidence=[])]},
                    {self.check: [product, dict(content, outcome="error")]},
                    {self.check: [dict(product, source="private-mock"), content]},
                    {self.check: [dict(product, source="api"), content]}]:
            if bad is not None:
                self.supply(bad)
            self.assertEqual(self.produce(self.delivery, {"queue": action})["outcome"], "UNVERIFIED")
        for result in ("REJECT", "REVISE", "UNVERIFIED", "PRODUCT GAP"):
            self.supply({self.check: [dict(content, outcome=result)]})
            self.assertEqual(self.produce(self.delivery, {"asset": action})["outcome"], result)
        action.assert_not_called()

    def test_checkpoint_review_and_handoff_recheck_the_chain(self):
        self.create(self.simple)
        run = self.open_run()
        self.call("save", run, 2, "draft", data="blocked", ok=False)
        self.assertEqual(self.call("resume", run)["next"], [])
        self.supply(self.packet())  # direct review did not include evidence checkpoint
        self.call("save", run, 2, "draft", data="blocked", ok=False)
        path = self.supply(self.packet(run=run))
        self.call("save", run, 2, "draft", data="supported")
        trace = dict(skills=[], decisions={}, holds=[], outcome="ready",
                     observations=[dict(check=self.check, result="fail")])
        review = dict(summary="Checked", checks={}, trace=trace)
        self.call("save", run, 3, "reviewed", "--trace", data=review, ok=False)
        trace["observations"][0]["result"] = "pass"
        path.unlink()
        self.call("save", run, 3, "reviewed", "--trace", data=review, ok=False)
        self.supply(self.packet(run=run))
        self.call("save", run, 3, "reviewed", "--trace", data=review)
        child = self.call("handoff", run, "pack", data=self.delivery)["run"]
        self.call("save", child, 1, "evidence", data="verified")
        path.unlink()
        self.call("handoff", run, "pack", data=self.delivery, ok=False)
        self.call("save", child, 2, "draft", data="blocked", ok=False)
        self.assertEqual(self.call("resume", child)["preflight"]["check"], "upstream")
        self.review(self.start("pack")["run"])  # unrelated

    def test_execution_retry_and_resume_revalidate(self):
        self.create(self.simple)
        run = self.open_run()
        packet = self.packet(run=run)
        self.supply(packet)
        queued, provider = Mock(), Mock()
        workspace.perform(run, "queue", self.subject, queued)
        queued.assert_called_once()
        with patch("preconditions.time.time", return_value=time.time() + 86401):
            for step in ("execute", "provider", "execute"):
                self.assertEqual(workspace.perform(run, step, self.subject, provider)["outcome"], "UNVERIFIED")
        for field in ("promise", "scope", "revision", "request"):
            changed = dict(self.subject, **{field: "changed"})
            workspace.perform(run, "execute", changed, provider)
        packet[self.check][1]["observed_at"] = 1
        self.supply(packet)
        self.assertEqual(self.call("resume", run)["preflight"]["outcome"], "UNVERIFIED")
        self.call("guard", run, "execute", data=self.subject, ok=False)
        provider.assert_not_called()

    def test_advisory_and_blocking_trace(self):
        trace = dict(skills=[], decisions={}, holds=[], outcome="ready",
                     observations=[dict(check=self.check, result="fail")])
        legacy = dict(selection=dict(specialists={}, checks=[self.check]))
        self.assertEqual(workspace.validate_trace(trace, legacy)["outcome"], "ready")
        start = dict(selection=workspace.snapshot(self.simple, "lessons"), subject=self.subject)
        for result in ("fail", "missing-input", "missing-skill", "stale", "conflict", "deliberate"):
            trace["observations"][0]["result"] = result
            with self.assertRaises(ValueError):
                workspace.validate_trace(trace, start)
            workspace.validate_trace(dict(trace, outcome="held", holds=[self.check]), start)
        with self.assertRaises(ValueError):
            workspace.validate_trace(dict(trace, observations=[]), start)

    def test_migrate_preview_and_restore_without_rewriting_history(self):
        del self.flow["preconditions"]
        self.create(self.simple)
        run = self.start("lessons")["run"]
        self.call("save", run, 1, "evidence", data="checked")
        old = self.call("resume", run)["history"]
        preview = self.call("edit", self.space, script="tune", data=self.edit)
        self.assertEqual(preview["requires_recheck"], [run])
        point = self.call("edit", self.space, "--approve", preview["digest"], data=self.edit,
                          script="tune")["restore_point"]
        self.call("save", run, 2, "draft", data="blocked", ok=False)
        self.assertEqual(self.call("resume", run)["history"], old)
        undo = self.call("restore", self.space, data=dict(point=point), script="tune")
        self.call("restore", self.space, "--approve", undo["digest"], data=dict(point=point), script="tune")
        self.call("save", run, 2, "draft", data="original rules")

    def test_delegation_cannot_replace_changed_or_missing_subject_fields(self):
        self.create(self.simple)
        run = self.open_run()
        self.supply(self.packet(run=run))
        context = dict(space=self.space, workflow="lessons", layout=1, run=run, subject=self.subject)
        brief = dict(example(), workspace=context, scope=self.subject["scope"], revision=self.subject["revision"])
        self.assertIn("page", self.call("start", script="coordination", data=brief)["ready"])
        for key in ("scope", "revision"):
            for value in ("changed", None):
                with self.subTest(key=key, value=value):
                    subject = dict(self.subject)
                    if value is None:
                        del subject[key]
                    else:
                        subject[key] = value
                    context["subject"] = subject
                    self.call("start", script="coordination", data=brief, ok=False)

    def test_read_only_review_requires_isolated_assignment(self):
        self.create(self.simple)
        brief = dict(example(), workspace=dict(space=self.space, workflow="lessons", layout=1, read_only=True))
        del brief["plan"]["needs"]["page"]["independent"]
        key = self.call("start", script="coordination", data=brief)["run"]
        event = dict(op="reserve", job="page", revision=brief["revision"], access="read only")
        packet = self.call("advance", key, 0, script="coordination", data=event)["packets"]["page"]
        self.assertTrue(packet["read_only"])
        self.assertTrue(packet["independent"])
        assign = dict(op="assign", job="page", worker="reader", ticket=packet["ticket"], isolated=False)
        self.call("advance", key, 1, script="coordination", data=assign, ok=False)
        self.call("advance", key, 1, script="coordination", data=dict(assign, isolated=True))

    def test_agenda_checks_execution_when_assignment_is_exempt(self):
        self.edit["value"][self.check]["steps"] = ["queue", "execute"]
        self.create(self.simple)
        run = self.open_run()
        context = dict(space=self.space, workflow="lessons", layout=1, run=run, subject=self.subject)
        brief = dict(example(), workspace=context, scope=self.subject["scope"], revision=self.subject["revision"])
        key = self.call("start", script="coordination", data=brief)["run"]
        path = self.supply(self.packet(run=run))
        self.call("advance", key, 0, script="coordination", data=dict(op="defer", job="bill", until=1, reason="later"))
        self.assertTrue(self.call("agenda", key, script="coordination")[0]["due"])
        path.unlink()
        self.assertFalse(self.call("agenda", key, script="coordination")[0]["due"])
        self.call("advance", key, 1, script="coordination", data=dict(op="wake", job="bill"), ok=False)
        self.assertEqual(len(self.call("history", key, script="coordination")["events"]), 1)

    def test_consultation_and_deferred_assignment_recheck(self):
        self.create(self.simple)
        run = self.open_run()
        brief = example()
        context = dict(space=self.space, workflow="lessons", layout=1)
        brief.update(workspace=context, scope=self.subject["scope"], revision=self.subject["revision"])
        def coord(*args, **kwargs):
            return self.call(*args, script="coordination", **kwargs)
        coord("start", data=brief, ok=False)
        audit = coord("start", data=dict(brief, workspace=dict(context, read_only=True)))
        self.assertEqual(audit["authority"], "read-only consultation")
        context.update(run=run, subject=self.subject)
        state = coord("start", data=brief)
        self.assertEqual(state["ready"], [])
        key = state["run"]
        reserve = dict(op="reserve", job="page", revision=brief["revision"], access="scoped")
        coord("advance", key, 0, data=reserve, ok=False)
        path = self.supply(self.packet(run=run))
        coord("advance", key, 0, data=dict(op="defer", job="bill", until=1, reason="later"))
        packet = coord("advance", key, 1, data=reserve)["packets"]["page"]
        self.assertEqual(packet["parent_run"], run)
        path.unlink()
        self.assertFalse(coord("agenda", key)[0]["due"])
        coord("advance", key, 2, data=dict(op="wake", job="bill"), ok=False)
        coord("advance", key, 2, data=dict(op="assign", job="page", worker="author",
                                          ticket=packet["ticket"], isolated=True), ok=False)
        self.assertEqual(coord("inspect", key)["packets"], {})
        self.assertEqual(len(coord("history", key)["events"]), 2)

    def test_scoped_steps_and_separately_requested_tutorial(self):
        rule = self.edit["value"][self.check]
        rule.update(except_scopes=["internal-notes"], steps=["script", "draft", "queue", "execute"])
        self.create(self.simple)
        spy = Mock()
        notes = dict(self.delivery, subject=dict(self.subject, scope="internal-notes"))
        self.assertEqual(self.produce(notes, {"draft": spy})["outcome"], "READY")
        self.assertEqual(self.produce(self.delivery, {"prototype": spy})["outcome"], "READY")
        self.assertEqual(self.produce(self.delivery, {"script": spy})["outcome"], "UNVERIFIED")
        self.supply(self.packet())
        self.subject.update(scope="build-tutorial", promise="Build a parser using the webhook API",
                            request="Write a tutorial for building the parser", revision="build-1")
        self.assertEqual(self.produce(self.delivery, {"draft": spy})["outcome"], "UNVERIFIED")
        self.subject["item"] = "parser-tutorial"
        self.delivery = self.request("lesson")
        tutorial = self.packet()
        for row in tutorial[self.check]:
            row.update(receipt=row["receipt"] + "-new", reason="Checked the requested build",
                       evidence=["Reproduced parser tutorial with the public API"])
        self.supply(tutorial)
        self.assertEqual(self.produce(self.delivery, {"draft": spy})["outcome"], "READY")
        self.assertEqual(spy.call_count, 3)

    def test_changed_resource_and_disputed_source_stop_before_draft(self):
        self.flow["uses"] = {"guide": {"access": "read", "checks": ["version"]}}
        self.simple["resources"] = {"guide": {"reference": "customer help", "revision": "1"}}
        self.create(self.simple)
        run = self.open_run()
        self.supply(self.packet(run=run))
        self.assertEqual(self.call("resume", run)["preflight"]["outcome"], "READY")
        self.simple["resources"]["guide"]["revision"] = "2"
        self.call("revise", self.space, 1, data=self.simple)
        self.call("save", run, 2, "draft", data="changed source", ok=False)
        new = self.call("start", self.space, "--workflow", "lessons", data=self.delivery)["run"]
        row = dict(question="What ships?", source="guide", reader="product", scope="public",
                   freshness=dict(revision="2", required="2"), conflict="stop",
                   state="disputed", evidence="guide and actual account disagree")
        self.call("bind", new, 1, data=dict(as_of="2026-08-12T00:00:00Z", bindings=[row]))
        self.supply(self.packet(run=new))
        self.assertIn("disputed", self.call("resume", new)["preflight"]["reason"])
        self.call("save", new, 2, "draft", data="disputed", ok=False)

    def test_direct_cli_and_all_protected_steps_fail_closed(self):
        self.create(self.simple)
        brief = self.request("roundup")
        path = self.supply(self.packet("roundup"), "roundup")
        failure = self.call("guard", self.space, "script", "--workflow", "lessons", data=brief, ok=False)
        self.assertEqual(json.loads(failure)["outcome"], "PRODUCT GAP")
        spy = Mock()
        for step in ("assign", "prototype", "script", "draft", "asset", "queue", "execute", "provider", "revise"):
            self.assertEqual(self.produce(brief, {step: spy})["outcome"], "PRODUCT GAP")
        path.write_text('{"product-readiness": [], "product-readiness": []}')
        self.assertEqual(self.produce(brief, {"assign": spy})["outcome"], "UNVERIFIED")
        spy.assert_not_called()
        self.supply(self.packet())
        self.assertEqual(self.call("guard", self.space, "script", "--workflow", "lessons",
                                   data=self.delivery)["outcome"], "READY")

    def test_promoted_check_and_held_trace_cannot_dispatch_again(self):
        self.flow["checks"] = [self.check, "tone"]
        self.create(self.simple)
        run = self.open_run()
        self.supply(self.packet(run=run))
        self.call("save", run, 2, "draft", data="review me")
        trace = dict(skills=[], decisions={}, holds=[self.check], outcome="held",
                     observations=[dict(check=self.check, result="fail"), dict(check="tone", result="fail")])
        self.call("save", run, 3, "reviewed", "--trace", data=dict(summary="held", checks={}, trace=trace))
        self.call("handoff", run, "pack", data=self.delivery, ok=False)
        self.call("guard", run, "provider", data=self.subject, ok=False)
        self.assertEqual(self.call("resume", run)["preflight"]["outcome"], "UNVERIFIED")

    def test_live_project_returns_are_ephemeral_and_a_stop_needs_no_positive_attestation(self):
        self.create(self.simple)
        packet = self.packet()
        def decide():
            return workspace.guard(self.space, "assign", self.delivery, workflow="lessons", reviews=packet)
        self.assertEqual(decide()["outcome"], "READY")
        self.assertEqual(workspace.guard(self.space, "assign", self.delivery, workflow="lessons")["outcome"],
                         "UNVERIFIED")
        packet[self.check][0]["isolated"] = False
        self.assertEqual(decide()["outcome"], "UNVERIFIED")
        packet[self.check] = [dict(packet[self.check][0], outcome="PRODUCT GAP")]
        self.assertEqual(decide()["outcome"], "PRODUCT GAP")
