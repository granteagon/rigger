"""Exercise the portable Content and Design disciplines with synthetic feedback in a clean home."""
import json
import re
from pathlib import Path
from test_workspace import WorkspaceCase


class EditorialTest(WorkspaceCase):
    def test_positioning_precedes_outline_and_returns_after_layout(self):
        guide = (Path(__file__).resolve().parents[1] / "site/content.md").read_text()
        # Check when the reviews happen and who owns them, leaving the prose to editors.
        outline = re.search(r"^\d+\. \*\*Outline", guide, re.M)
        self.assertIsNotNone(outline)
        positioning = guide[:outline.start()].lower()
        self.assertIn("positioning", positioning)
        self.assertIn("reader’s outcome", positioning)
        self.assertIn("with and without rigger", positioning)
        self.assertIn("work saved", positioning)
        self.assertRegex(positioning, r"decide or do next")
        self.assertRegex(guide[outline.end():].lower(), r"after layout[^.]*positioning")

    def test_five_reviews_have_owners(self):
        guide = (Path(__file__).resolve().parents[1] / "site/content.md").read_text()
        reviews = guide.split("## Five reviews", 1)[1].split("\n## ", 1)[0]
        owners = {"Historical comparison": "editor", "Product experience": "research",
                  "Audience recognition": "strategist", "Responsibility": "writer",
                  "Conversation": "editor"}
        for review, owner in owners.items():
            with self.subTest(review=review):
                paragraph, = (line for line in reviews.splitlines() if f"**{review}." in line)
                self.assertIn(owner, paragraph.lower())

    def test_assessments_are_separate_before_planning(self):
        site = Path(__file__).resolve().parents[1] / "site"
        self.create(json.loads((site / "content.json").read_text()))
        content = self.start("content-assess")
        self.review(content["run"], "Unshared opinion")
        design = self.start("design-assess")
        self.assertNotIn("Unshared opinion", json.dumps(design))
        self.assertEqual(content["selection"]["discipline"], "content")
        self.assertEqual(design["selection"]["discipline"], "design")
        self.assertIn("strategist", content["selection"]["specialists"])
        self.assertTrue({"art-direction", "information-architecture"} <= set(design["selection"]["specialists"]))
        self.review(design["run"])
        for assessment in (content, design):
            self.call("handoff", assessment["run"], "web", data=self.brief, ok=False)
        self.assertIn("creative-exploration", self.start("design-plan")["selection"]["specialists"])

    def test_editorial_decision_and_review_boundary(self):
        site = Path(__file__).resolve().parents[1] / "site"
        self.create(json.loads((site / "content.json").read_text()))
        rule = dict(id="example", revision=1, owner="editorial", subject="example",
                    value="Show the missed date.", scope="discipline", status="approved",
                    audience=["web", "guides", "readme"], evidence="private draft notes",
                    approval="synthetic editor")
        preview = self.call("decide", self.space, data=rule)
        self.assertFalse(preview["broader_sharing"])
        self.assertEqual(self.call("recall", self.space, "web")["decisions"], [])
        self.call("decide", self.space, "--approve", preview["preview"], data=rule)
        for name in rule["audience"]:
            run = self.start(name)
            for role in ("voice", "research", "strategist", "writer", "editor"):
                self.assertIn(role, run["selection"]["specialists"])
            decision, = run["knowledge"]["decisions"]
            self.assertEqual(decision["value"], rule["value"])
            self.assertNotIn(rule["evidence"], json.dumps(run))
        for name in ("design-assess", "design-plan", "design-critique", "design-review", "check", "discovery"):
            selection = self.start(name)["selection"]["specialists"]
            self.assertFalse({"strategist", "design-reviewer"}.intersection(selection))
            self.assertEqual(self.call("recall", self.space, name)["decisions"], [])

        brief = {"task": "Review the reader’s next action", "sources": ["approved public brief"]}
        plan = self.start("design-plan")
        self.assertEqual(plan["selection"]["discipline"], "design")
        self.call("handoff", plan["run"], "web", data=brief, ok=False)
        self.review(plan["run"])
        for name in rule["audience"]:
            with self.subTest(surface=name):
                author = self.call("handoff", plan["run"], name, data=brief)["run"]
                self.assertEqual(self.call("resume", author)["knowledge"]["decisions"][0]["id"], "example")
                self.review(author)
                self.call("handoff", author, "check", data=brief, ok=False)
                self.call("handoff", author, "design-review", data=brief, ok=False)
                critic = self.call("handoff", author, "design-critique", data=brief)["run"]
                fresh = self.call("resume", critic)
                self.assertEqual(list(fresh["selection"]["specialists"]), ["independent-critique"])
                self.assertNotIn(rule["value"], json.dumps(fresh))
                self.call("handoff", critic, "design-review", data=brief, ok=False)
                self.review(critic)
                self.call("handoff", critic, "check", data=brief, ok=False)
                review = self.call("handoff", critic, "design-review", data=brief)["run"]
                self.assertEqual(self.call("handoff", critic, "design-review", data=brief)["run"], review)
                state = self.call("resume", review)
                self.assertEqual(state["selection"]["discipline"], "design")
                self.assertIn("visual-acceptance", state["selection"]["specialists"])
                self.assertEqual(state["knowledge"]["decisions"], [])
                self.assertNotIn(rule["value"], json.dumps(state))
                self.assertNotIn("Private working draft", json.dumps(state))
                self.call("save", review, 1, "evidence", data="Rendered at two widths")
                self.call("save", review, 2, "draft", data="Phone hides the decision")
                self.call("save", review, 3, "revise", data="Correct the layout and repeat")
                self.call("handoff", review, "check", data=brief, ok=False)
                self.assertEqual(self.call("resume", review)["next"], ["draft"])
                self.call("save", review, 4, "draft", data="Revised phone and desktop render")
                self.call("save", review, 5, "reviewed", data="Decision visible in both sizes")
                check = self.call("handoff", review, "check", data=brief)["run"]
                self.assertNotIn(rule["value"], json.dumps(self.call("resume", check)))
                self.review(check)
                if name != "readme":
                    search = self.call("handoff", check, "discovery", data=brief)
                    self.assertEqual(search["target"], "discovery")
