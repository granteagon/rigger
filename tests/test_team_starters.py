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
