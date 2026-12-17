"""Run private retrospective journeys through an installed skill, without Git."""
import json

from test_workspace import WorkspaceCase


class RetrospectiveTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        self.spec = {"name": "Engineering", "factories": {"dev": {"owner": "Local owner"}},
                     "specialists": {"visual": "approved-visual-review"},
                     "resources": {"brief": {"reference": "Private input", "revision": "a"}},
                     "workflows": {"build": {"factory": "dev", "purpose": "Review changes",
                                             "uses": {"brief": {"access": "read", "checks": ["source"]}}}}}

    def finish(self, practice, workflow="build", **observations):
        key = self.start(workflow, practice)["run"]
        self.call("save", key, 1, "evidence", data="Private source details")
        self.call("save", key, 2, "draft", data="Unshared draft")
        review = {"summary": "Reviewed", "checks": {"brief": {"source": "Verified"}}}
        self.call("save", key, 3, "reviewed", data=review if workflow == "build" else "Reviewed")
        note = "Keep evidence separate.\nRigger observation " + json.dumps(dict(practice=practice, **observations))
        self.call("save", key, 4, "learning", data=note)
        return key

    def pair(self, field, name="remedy"):
        self.create(self.spec)
        runs = [self.finish(practice, **{field: tag}) for practice, tag in
                (("components", "design"), ("remediation", "inventory")) for _ in range(2)]
        self.packet = dict(runs=runs, focus="remediation", name=name)
        return runs

    def retro(self, op="preview", *args, ok=True):
        return self.call(op, self.space, *args, script="retrospective", data=self.packet, ok=ok)

    def test_one_off_unreviewed_duplicate_and_foreign_runs(self):
        self.create(self.spec)
        key = self.finish("components", review="visual")
        self.packet = dict(runs=[key], focus="components", name="visual")
        self.assertIsNone(self.retro()["suggestion"])
        self.retro("apply", "wrong", ok=False)
        for runs in ([key, key], [self.start("build")["run"]], ["w-" + "a"*16 + "/" + "b"*16]):
            self.packet["runs"] = runs
            self.retro(ok=False)
        self.assertEqual(self.call("structure", self.space)["revision"], 1)
        self.assertFalse((self.base / "adoptions").exists())

    def test_repeat_without_a_difference_is_still_one_workflow(self):
        self.create(self.spec)
        runs = [self.finish(practice, review="same") for practice in ("components", "remediation")
                for _ in range(2)]
        self.packet = dict(runs=runs, focus="remediation", name="visual")
        self.assertIsNone(self.retro()["suggestion"])
        self.assertEqual(self.call("structure", self.space)["revision"], 1)

    def test_review_only_and_persistent_decline(self):
        runs = self.pair("review", "visual")
        view = self.retro()
        self.assertEqual(view["suggestion"], "skill")
        self.assertEqual(view["after"]["build"]["skills"], ["visual"])
        self.assertEqual(view["before"]["build"]["skills"], [])
        self.retro("decline", view["digest"])
        runs.append(self.finish("components", review="design"))
        self.assertEqual(self.retro()["reason"], "Previously declined.")
        self.retro("apply", view["digest"], ok=False)
        self.assertEqual(self.call("structure", self.space)["definition"], self.spec)

    def test_distinct_evidence_preview_apply_undo_and_retired_history(self):
        runs = self.pair("evidence")
        view = self.retro()
        self.assertEqual(view["suggestion"], "workflow")
        self.assertEqual(view["differences"]["evidence"], {"components": "design", "remediation": "inventory"})
        self.assertEqual(set(r["run"] for r in view["citations"]), set(runs))
        self.assertNotIn("Private", json.dumps(view))
        self.assertEqual(view["before"]["build"]["references"]["brief"]["access"], "read")
        self.assertEqual(view["after"]["remedy"]["references"], {})
        self.assertEqual(view["after"]["remedy"]["factory"], "dev")
        self.assertEqual(view["new_access"], [])
        self.assertEqual(self.call("structure", self.space)["definition"], self.spec)
        original = self.call("resume", runs[0])
        evidence = self.base / "runs" / runs[0].split("/")[1] / "00000001.json"
        saved = evidence.read_bytes()
        evidence.write_text(json.dumps(dict(json.loads(saved), content="Changed source")))
        self.retro("apply", view["digest"], ok=False)
        evidence.write_bytes(saved)
        self.packet["name"] = "other"
        self.retro("apply", view["digest"], ok=False)
        self.packet["name"] = "remedy"
        receipt = self.retro("apply", view["digest"])
        self.assertEqual(receipt["revision"], 2)
        new = self.start("remedy")
        self.assertEqual(new["selection"]["resources"], {})
        self.assertFalse(new["knowledge"]["decisions"])
        revised = self.call("structure", self.space)["definition"]
        self.assertEqual(self.retro("undo", receipt["adoption"])["revision"], 3)
        self.assertEqual(self.call("structure", self.space)["definition"], self.spec)
        self.assertEqual(self.call("resume", runs[0]), original)
        self.assertTrue(self.call("resume", new["run"])["context_changed"])
        self.call("save", new["run"], 1, "evidence", data="later", ok=False)
        self.call("revise", self.space, 3, data=revised, ok=False)
        receipts = list((self.base / "adoptions").iterdir())
        self.assertIn("retired workflow", self.retro(ok=False))
        self.retro("apply", receipt["adoption"], ok=False)
        self.assertEqual(list((self.base / "adoptions").iterdir()), receipts)
        self.retro("undo", receipt["adoption"], ok=False)

    def test_handoff_pause_and_safe_reversal(self):
        self.spec["workflows"]["review"] = {"factory": "dev", "purpose": "Check changes"}
        self.spec["workflows"]["build"]["handoffs"] = {"review": "Reviewed result"}
        runs = self.pair("work")
        view = self.retro()
        self.assertEqual(set(view["handoffs_paused"]), set(runs))
        receipt = self.call("handoff", runs[0], "review", data=self.brief)
        self.retro("apply", view["digest"])
        self.call("handoff", runs[1], "review", data=self.brief, ok=False)
        self.retro("undo", view["digest"])
        self.assertEqual(self.call("handoff", runs[0], "review", data=self.brief), receipt)
        self.assertEqual(self.call("handoff", runs[1], "review", data=self.brief)["target"], "review")

    def test_regrouping_cannot_restore_external_reader_access(self):
        self.spec["factories"]["dev"]["discipline"] = "engineering"
        for key in ("fix", "publish"):
            self.spec["factories"][key] = {"owner": key}
            self.spec["workflows"][key] = {"factory": key, "purpose": key}
        self.create(self.spec)
        row = dict(id="name", owner="dev", subject="identity", value="Private value",
                   scope="shared", audience=["publish"], approval="owner", status="approved",
                   evidence="Review", revision=1)
        token = self.call("decide", self.space, data=row)["preview"]
        self.call("decide", self.space, "--approve", token, "--broaden", data=row)
        del self.spec["factories"]["dev"]["discipline"]
        self.call("revise", self.space, 1, data=self.spec)
        reader = self.start("publish")
        self.assertFalse(reader["knowledge"]["decisions"])
        runs = [self.finish(flow, flow, group="engineering") for flow in ("build", "fix") for _ in range(2)]
        self.packet = dict(runs=runs, focus="build", name="engineering")
        preview = self.retro()
        self.assertNotIn("digest", preview)
        self.assertNotIn("Private value", json.dumps(preview))
        self.assertEqual(preview["visibility_gains"], {"publish": ["name"]})
        self.assertEqual(preview["runs_to_recheck"], [reader["run"]])
        self.retro("apply", "wrong", ok=False)
        self.assertEqual(self.call("structure", self.space)["revision"], 2)
        self.call("save", reader["run"], 1, "evidence", data="Current")

    def test_permissions_choose_isolation_and_stale_undo_fails(self):
        self.pair("permissions")
        view = self.retro()
        self.assertEqual(view["suggestion"], "factory")
        self.assertEqual(view["after"]["remedy"]["factory"], "remedy")
        self.assertFalse(view["after"]["remedy"]["skills"])
        receipt = self.retro("apply", view["digest"])
        spec = self.call("structure", self.space)["definition"]
        spec["name"] = "Changed"
        self.call("revise", self.space, 2, data=spec)
        self.retro("undo", receipt["adoption"], ok=False)
        self.assertEqual(self.call("structure", self.space)["definition"], spec)

    def test_existing_factories_group_only_on_repeated_shared_label(self):
        self.spec["factories"]["fixes"] = {"owner": "Quality"}
        self.spec["workflows"]["fix"] = {"factory": "fixes", "purpose": "Remediation"}
        self.create(self.spec)
        runs = [self.finish(practice, flow, group="engineering") for practice, flow in
                (("components", "build"), ("remediation", "fix")) for _ in range(2)]
        self.packet = dict(runs=runs, focus="components", name="engineering")
        preview = self.retro()
        row = dict(id="checks", owner="dev", subject="evidence", value="Private decision",
                   scope="shared", audience=["fix"], approval="owner", status="approved",
                   evidence="Review", revision=1)
        token = self.call("decide", self.space, data=row)["preview"]
        self.call("decide", self.space, "--approve", token, "--broaden", data=row)
        self.retro("apply", preview["digest"], ok=False)
        preview = self.retro()
        self.assertEqual(preview["decision_changes"]["fix"]["lost"], ["checks"])
        self.assertNotIn("Private decision", json.dumps(preview))
        self.assertEqual(preview["suggestion"], "discipline")
        self.assertEqual(set(preview["runs_becoming_read_only"]), set(runs))
        self.assertEqual(preview["context_changes"], ["build", "fix"])
        self.retro("apply", preview["digest"])
        self.assertTrue(self.call("resume", runs[0])["context_changed"])
        self.retro("undo", preview["digest"])
        self.assertEqual(self.call("structure", self.space)["definition"], self.spec)
