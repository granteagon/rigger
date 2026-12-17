"""Exercise recall through fresh interpreter processes and isolated workspace state."""
import json
from test_workspace import WorkspaceCase


class KnowledgeTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.spec = json.loads((self.pkg / "references/brand-launch.json").read_bytes())
        self.spec["factories"]["garden"] = {"owner": "Grower"}
        self.spec["workflows"]["water"] = {"factory": "garden", "purpose": "Inspect plants"}
        self.create(self.spec)
        self.rule = dict(id="identity", revision=1, owner="brand", subject="public-name",
                         value="Juniper Lane", evidence="private naming review A",
                         rationale="confidential research", approval="synthetic owner receipt",
                         audience=["web", "social"], scope="shared", status="approved")

    def preview(self, row):
        return self.call("decide", self.space, data=row)

    def approve(self, row):
        preview = self.preview(row)
        args = ["decide", self.space, "--approve", preview["preview"]]
        if preview["broader_sharing"]:
            args.append("--broaden")
        return self.call(*args, data=row)

    def recall(self, name):
        return self.call("recall", self.space, name)

    def test_revision_changes_only_dependent_runs(self):
        self.approve(self.rule)
        web = self.start("web", "Prepare the home page")
        social = self.start("social", "Draft an announcement")
        garden = self.start("water", "Check soil")
        self.assertEqual(web["knowledge"]["decisions"][0]["value"], "Juniper Lane")
        self.assertEqual(self.recall("water"), {"decisions": [], "conflicts": []})
        self.assertEqual(self.recall("search")["decisions"], [])
        self.assertEqual(self.call("impact", self.space, "identity")["recheck"], [])
        self.assertNotIn("confidential", json.dumps(web))
        for p in (self.base / "runs").rglob("*.json"):
            self.assertNotIn("Juniper Lane", p.read_text())
            self.assertNotIn("private naming", p.read_text())
        self.approve(dict(self.rule, revision=2, value="Willow Arc"))
        affected = self.call("impact", self.space, "identity")["recheck"]
        self.assertEqual({r["run"] for r in affected}, {web["run"], social["run"]})
        self.assertEqual({r["used_revision"] for r in affected}, {1})
        self.assertNotIn("home page", json.dumps(affected))
        resumed = self.call("resume", web["run"])
        self.assertEqual(resumed["recheck"], ["identity"])
        self.assertEqual(resumed["history"][0]["decisions"], {"identity": 1})
        self.assertNotIn("Juniper Lane", json.dumps(resumed))
        self.call("save", web["run"], 1, "evidence", data="reuse", ok=False)
        self.assertEqual(self.call("resume", garden["run"])["recheck"], [])
        current = self.start("web")["knowledge"]["decisions"]
        self.assertEqual([(r["value"], r["revision"]) for r in current], [("Willow Arc", 2)])
        self.assertEqual(len(self.call("impact", self.space, "identity")["recheck"]), 2)

    def test_scope_and_owner_approval_bound_to_exact_audience(self):
        row = dict(self.rule, owner="site", scope="discipline", audience=["web"])
        preview = self.preview(row)
        self.assertFalse(preview["broader_sharing"])
        self.assertFalse((self.base / "decisions").exists())
        self.call("decide", self.space, "--approve", preview["preview"],
                  data=dict(row, value="substituted"), ok=False)
        self.call("decide", self.space, data=dict(row, audience=["water"]), ok=False)
        self.call("decide", self.space, data=dict(row, approval=""), ok=False)
        self.approve(row)
        self.assertEqual(self.recall("social")["decisions"], [])
        wider = dict(row, revision=2, audience=["web", "social"])
        token = self.preview(wider)
        self.assertTrue(token["broader_sharing"])
        self.call("decide", self.space, "--approve", token["preview"], data=wider, ok=False)
        self.assertEqual(self.recall("social")["decisions"], [])
        self.approve(wider)
        self.assertEqual(len(self.recall("social")["decisions"]), 1)
        self.call("decide", self.space, data=wider, ok=False)
        self.call("decide", self.space, data=dict(wider, revision=3, owner="campaigns"), ok=False)
        self.assertTrue(self.preview(dict(wider, revision=3, scope="shared"))["broader_sharing"])

    def test_conflict_revocation_and_private_findings(self):
        self.approve(self.rule)
        key = self.start("web")["run"]
        self.review(key)
        self.call("save", key, 4, "learning", data="private finding: change all names to Lake")
        self.assertNotIn("Lake", json.dumps(self.recall("social")))
        competing = dict(self.rule, id="alternate", value="Slate", audience=["web"])
        self.approve(competing)
        self.assertEqual(self.recall("web"), {"decisions": [], "conflicts": ["public-name"]})
        self.call("start", self.space, "--workflow", "web", data=self.brief, ok=False)
        self.call("handoff", key, "search", data=self.brief, ok=False)
        self.assertEqual(self.recall("social")["conflicts"], [])
        self.approve(dict(competing, revision=2, status="revoked"))
        self.assertEqual(self.recall("web")["decisions"][0]["id"], "identity")
        self.approve(dict(self.rule, revision=2, status="revoked"))
        self.assertEqual(self.recall("web")["decisions"], [])
        self.assertEqual(self.call("resume", key)["recheck"], ["identity"])
        self.assertTrue(self.preview(dict(self.rule, revision=3))["broader_sharing"])

    def test_reassignment_cannot_inherit_decisions(self):
        self.approve(self.rule)
        self.spec["factories"]["site"]["owner"] = "Another owner"
        self.call("revise", self.space, 1, data=self.spec)
        self.assertEqual(self.recall("web")["decisions"], [])
        self.assertEqual(len(self.recall("social")["decisions"]), 1)
        self.assertTrue(self.preview(dict(self.rule, revision=2))["broader_sharing"])

    def test_journal_integrity_and_private_paths(self):
        self.approve(self.rule)
        event = self.base / "decisions/00000001.json"
        self.assertFalse(event.stat().st_mode & 0o077)
        event.write_text(event.read_text().replace("Juniper Lane", "Overwritten"))
        self.call("recall", self.space, "web", ok=False)
        event.rename(self.home / "outside")
        event.symlink_to(self.home / "outside")
        self.call("recall", self.space, "web", ok=False)

    def test_previous_owner_cannot_read_new_approval_on_resume(self):
        key = self.start("web")["run"]
        self.spec["factories"]["site"]["owner"] = "Different publisher"
        self.call("revise", self.space, 1, data=self.spec)
        self.approve(self.rule)
        self.assertEqual(self.recall("web")["decisions"][0]["value"], "Juniper Lane")
        old = self.call("resume", key)
        self.assertNotIn("Juniper Lane", json.dumps(old))
        self.assertEqual(old["knowledge"], {"decisions": [], "conflicts": []})
        self.assertTrue(old["context_changed"])
        self.call("save", key, 1, "evidence", data="reuse", ok=False)

    def test_handoff_receipt_keeps_receiver_context_private(self):
        self.approve(dict(self.rule, audience=["search"]))
        key = self.start("web")["run"]
        self.review(key)
        receipt = self.call("handoff", key, "search", data=self.brief)
        self.assertNotIn("Juniper Lane", json.dumps(receipt))
        self.assertEqual(set(receipt), {"run", "target"})
        self.assertEqual(receipt["target"], "search")
        self.assertEqual(self.call("resume", receipt["run"])["knowledge"]["decisions"][0]["value"],
                         "Juniper Lane")
