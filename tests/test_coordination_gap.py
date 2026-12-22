"""An observed shortfall can inform a proposal but cannot approve one."""
import json

from test_workspace import WorkspaceCase


class CoordinationGapTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        self.simple["specialists"] = {"visual": "approved-visual-review"}
        self.create(self.simple)
        self.review_brief = {
            "plan": {"decision": "Review a packing label", "specialists": {},
                     "needs": {"label": {"capability": "layout", "why": "Check legibility"}}},
            "revision": "draft-a", "scope": "labels",
            "inputs": {"label": {"draft": "Private example"}},
            "workspace": {"space": self.space, "workflow": "pack", "layout": 1}}
        self.packet = {"diagnosis": "skill", "evidence": "New label layout needs a legibility check.",
                       "reuse": "An existing visual reviewer covers this.", "cost": "One local review."}
        self.run_id = self.record()

    def record(self):
        return self.call("start", script="coordination", data=self.review_brief)["run"]

    def gap(self, command="preview", *args, ok=True):
        return self.call(command, self.run_id, "label", *args, script="coordination_gap",
                         data=self.packet, ok=ok)

    def propose(self, field="review", name="visual", other="pack"):
        runs = []
        for practice in ("layout", "standard"):
            for _ in range(2):
                key = self.start("pack" if practice == "layout" else other)["run"]
                self.review(key)
                note = "Rigger observation " + json.dumps(
                    {"practice": practice, field: name if field == "group" else practice})
                self.call("save", key, 4, "learning", data=note)
                runs.append(key)
        self.packet["proposal"] = {"runs": runs, "focus": "layout", "name": name}

    def test_new_skill_and_availability_are_advisory_even_when_unbound(self):
        self.review_brief.pop("workspace")
        self.run_id = self.record()
        for diagnosis in ("new-skill", "availability", "access", "evidence"):
            self.packet["diagnosis"] = diagnosis
            preview = self.gap()
            self.assertNotIn("digest", preview)
            self.assertEqual(preview["capability"], "layout")
            self.assertNotIn("Private example", json.dumps(preview))
            self.gap("apply", "anything", ok=False)
        self.packet["diagnosis"] = "skill"
        self.packet["proposal"] = {"runs": [], "focus": "layout", "name": "visual"}
        self.gap(ok=False)
        self.assertEqual(self.call("structure", self.space)["revision"], 1)

    def test_solo_and_excluded_reviewer_do_not_imply_a_missing_skill(self):
        self.packet["proposal"] = {"runs": [], "focus": "layout", "name": "visual"}
        self.review_brief["plan"]["solo"] = True
        self.run_id = self.record()
        self.assertIn("scope or prerequisite", self.gap(ok=False))
        self.review_brief["plan"].update(solo=False, exclude=["alex"],
                                         specialists={"alex": {"layout": "Recent label tests"}})
        self.run_id = self.record()
        self.assertIn("scope or prerequisite", self.gap(ok=False))
        self.assertEqual(self.call("structure", self.space)["revision"], 1)

    def test_discipline_reports_affected_readers_before_approval(self):
        self.simple["factories"]["support"] = {"owner": "Helper"}
        self.simple["workflows"]["help"] = {"factory": "support", "purpose": "Check requests"}
        self.call("revise", self.space, 1, data=self.simple)
        self.review_brief["workspace"]["layout"] = 2
        self.run_id = self.record()
        self.propose("group", "operations", other="help")
        self.packet["diagnosis"] = "discipline"
        preview = self.gap()
        self.assertEqual(preview["change"]["context_changes"], ["help", "pack"])
        self.assertEqual(len(preview["change"]["runs_becoming_read_only"]), 4)
        self.assertEqual(self.call("structure", self.space)["definition"], self.simple)
        self.gap("apply", preview["digest"])
        grouped = self.call("structure", self.space)["definition"]["factories"]
        self.assertEqual({row["discipline"] for row in grouped.values()}, {"operations"})

    def test_exact_preview_only_then_existing_undo(self):
        self.propose()
        preview = self.gap()
        self.assertEqual(preview["change"]["after"]["pack"]["skills"], ["visual"])
        self.assertEqual(self.call("structure", self.space)["revision"], 1)
        self.assertNotIn("Private example", json.dumps(preview))
        self.gap("apply", ok=False)
        cost = self.packet["cost"]
        self.packet["cost"] = "New commercial dependency"
        self.gap("apply", preview["digest"], ok=False)
        self.packet["cost"] = cost
        original = self.run_id
        self.run_id = self.record()
        self.gap("apply", preview["digest"], ok=False)
        self.run_id = original
        self.assertEqual(self.call("structure", self.space)["revision"], 1)
        changed = self.gap("apply", preview["digest"])
        self.assertEqual(changed["revision"], 2)
        self.gap("apply", preview["digest"], ok=False)
        self.call("undo", self.space, changed["adoption"], script="retrospective")
        self.assertEqual(self.call("structure", self.space)["definition"], self.simple)

    def test_stale_or_declined_factory_proposal_cannot_apply(self):
        self.packet["diagnosis"] = "factory"
        self.propose("permissions", "labels")
        preview = self.gap()
        self.assertEqual(preview["change"]["after"]["labels"]["factory"], "labels")
        self.call("advance", self.run_id, 0, data={"op": "pause", "reason": "owner request"},
                  script="coordination")
        self.gap("apply", preview["digest"], ok=False)
        self.run_id = self.record()
        digest = self.gap()["digest"]
        self.gap("decline", digest)
        self.assertNotIn("digest", self.gap())
        self.gap("apply", digest, ok=False)
        self.assertEqual(self.call("structure", self.space)["revision"], 1)

    def test_reject_different_change_or_workflow(self):
        self.propose("work", "labels")
        self.gap(ok=False)
        self.packet["diagnosis"] = "workflow"
        self.assertEqual(self.gap()["change"]["suggestion"], "workflow")
        self.simple["workflows"]["other"] = {"factory": "shop", "purpose": "Other work"}
        self.call("revise", self.space, 1, data=self.simple)
        self.gap(ok=False)
        self.review_brief["workspace"].update(layout=2, workflow="other")
        self.run_id = self.record()
        self.gap(ok=False)

    def test_replanned_exclusion_is_not_a_missing_skill(self):
        self.review_brief["plan"]["exclude"] = ["alex"]
        self.run_id = self.record()
        self.call("advance", self.run_id, 0, script="coordination",
                  data=dict(op="replan", reason="Reviewer now available",
                            specialists={"alex": {"layout": "Label reviewer"}}))
        self.propose()
        self.assertIn("scope or prerequisite", self.gap(ok=False))
        self.assertEqual(self.call("structure", self.space)["revision"], 1)
