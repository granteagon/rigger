"""Installed data-only starter journeys. All sources and clocks are fictional."""
import json

from test_workspace import WorkspaceCase


class TeamCase(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""

    def demo(self, name, *others, ok=True):
        return self.call(name, *others, script="examples", ok=ok)

    def fixture(self, name):
        self.path = self.pkg / "fixtures" / (name + ".json")
        self.data = json.loads(self.path.read_bytes())
        return self.data["records"]

    def rerun(self, ok=True):
        self.path.write_text(json.dumps(self.data))
        return self.demo(self.path.stem, ok=ok)[0]


class SocialTest(TeamCase):
    def test_launch(self):
        result, marketing = self.demo("social-media-team", "marketing")
        self.assertEqual(marketing, self.demo("marketing")[0])
        first = result["first"]
        self.assertIn("50%", first["hold_reasons"]["metric"])
        self.assertNotIn("50%", json.dumps(first["draft"]))
        self.assertEqual(first["evidence"]["source"], "Shift Board release note 12")
        self.assertIn("open shifts", first["handoff"]["verified_fact"])
        short, long = first["draft"]["short_post"], first["draft"]["linkedin"]
        self.assertTrue(short.startswith(first["handoff"]["approved_name"]))
        self.assertIn("no exclamation", first["voice"]["short_post"])
        self.assertNotIn("!", short)
        self.assertIn("situation", first["voice"]["linkedin"])
        self.assertTrue(long.startswith("Someone called in sick."))
        self.assertIn(first["handoff"]["verified_fact"], long)
        self.assertIn("best update", short)
        self.assertIn("group chat", first["editor_revision"]["short_post"])
        later = result["later"]
        original = later["without_check"]
        self.assertEqual(original["item"], later["item"])
        self.assertEqual(original["evidence"], later["evidence"])
        self.assertIn("best update", original["draft"]["short_post"])
        self.assertNotIn("best update", later["draft"]["short_post"])
        self.assertIn("Saturday shift", later["draft"]["short_post"])
        self.assertEqual(later["applied"], [result["simulated_approval"]])
        self.assertEqual(result["needs_permission"]["approver"], "social-lead")

    def test_brand_scope_and_holds(self):
        result, = self.demo("social-media-team")
        club, withdrawn = result["other_cases"]
        self.assertEqual(result["first"]["specialist"], club["specialist"])
        self.assertFalse(club["applied"])
        self.assertNotIn("Lantern", json.dumps(club))
        self.assertIn("Thimble Stitch Club just landed!", club["draft"]["short_post"])
        self.assertIn("playful", club["voice"]["linkedin"])
        self.assertNotIn("artwork", club["handoff"])
        self.assertIn("asset", club["held"])
        self.assertNotIn("hot washes", json.dumps(withdrawn))
        self.assertIn("claim", withdrawn["held"])
        self.assertFalse(withdrawn["draft"])
        rows = self.fixture("social-media-team")
        rows[1]["status"] = "revoked"
        self.data["expected"][1].append("claim")
        rows[2]["asset_approved"] = True
        self.data["expected"][2].remove("asset")
        changed = self.rerun()
        self.assertFalse(changed["later"]["draft"])
        self.assertNotIn("Saturday", json.dumps(changed["later"]))
        self.assertEqual(result["first"], changed["first"])
        self.assertEqual(changed["other_cases"][0]["handoff"]["artwork"], "Sock photo")
        rows[2]["brand"] = rows[0]["brand"]
        self.rerun(ok=False)


class EngineeringTest(TeamCase):
    def test_contract_and_handoffs(self):
        result, basic = self.demo("engineering-department", "engineering")
        self.assertEqual(basic, self.demo("engineering")[0])
        self.assertEqual(basic["first"]["draft"], ["Navigation fix"])
        first = result["first"]
        self.assertTrue(all(test["result"] == "passed" for test in first["tests"].values()))
        self.assertEqual(first["draft"][0]["decision"], "hold")
        self.assertIn("order screen", first["hold_reasons"]["api-change"])
        self.assertEqual(first["draft"][1]["decision"], "eligible for review")
        sent, reply = first["handoffs"]
        self.assertEqual((sent["from"], sent["to"]), ("Triage", "API owner"))
        self.assertEqual(sent["reproduction"], {"endpoint": "Order detail", "api_revision": "api-81",
                         "client_revision": "ios-17", "required": ["id", "total_cents"],
                         "response_fields": ["id", "amount_cents"]})
        self.assertEqual((reply["from"], reply["to"]), ("API owner", "Release reviewer"))
        self.assertFalse(reply["compatible"])
        self.assertIn("decoder", reply["check"])
        self.assertIn("Keep total_cents", reply["proposed_fix"])
        self.assertIn("Restore", reply["rollback"])
        self.assertEqual(result["needs_permission"]["approver"], "maintainer")
        self.assertIn("merge and deploy", result["human_decision"])

    def test_second_and_compatible(self):
        result, = self.demo("engineering-department")
        case = result["later"]
        before = case["without_check"]
        for key in ("item", "tests", "candidate_fields", "supported_contract"):
            self.assertEqual(before[key], case[key])
        self.assertEqual(before["draft"][0]["decision"], "eligible for review")
        self.assertIn("ready_at", case["hold_reasons"]["api-change"])
        self.assertEqual(case["draft"][0]["decision"], "hold")
        compatible, gap = result["other_cases"]
        self.assertTrue(compatible["handoffs"][1]["compatible"])
        self.assertFalse(compatible["held"])
        self.assertEqual(compatible["draft"][0]["decision"], "eligible for review")
        self.assertIn("api-93, not api-94", gap["hold_reasons"]["api-change"])
        self.assertIn("Missing mobile tests", gap["hold_reasons"]["api-change"])
        self.assertEqual(gap["draft"][1]["decision"], "eligible for review")

    def test_recheck_per_revision(self):
        records = self.fixture("engineering-department")
        row = records[2]
        row["tests"]["fix"]["result"] = "failed"
        self.data["expected"][2] = ["independent-fix"]
        result = self.rerun()["other_cases"][0]
        self.assertEqual(result["draft"][0]["decision"], "eligible for review")
        self.assertEqual(result["draft"][1]["decision"], "hold")
        row["api"]["after"].remove("ready_at")
        self.data["expected"][2].append("api-change")
        self.assertIn("ready_at", self.rerun()["other_cases"][0]["hold_reasons"]["api-change"])
        row["tests"]["mobile"]["revision"] = "older-client"
        self.assertIn("older-client", self.rerun()["other_cases"][0]["hold_reasons"]["api-change"])
        row["tests"]["api"]["result"] = "unknown"
        self.rerun(ok=False)
