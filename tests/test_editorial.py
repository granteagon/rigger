"""Exercise the portable Content discipline with synthetic feedback in a clean home."""
import json
from pathlib import Path
from test_workspace import WorkspaceCase


class EditorialTest(WorkspaceCase):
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
            self.assertIn("voice", run["selection"]["specialists"])
            decision, = run["knowledge"]["decisions"]
            self.assertEqual(decision["value"], rule["value"])
            self.assertNotIn(rule["evidence"], json.dumps(run))
        for name in ("check", "discovery"):
            self.assertEqual(self.call("recall", self.space, name)["decisions"], [])

        web = self.start("web")["run"]
        brief = {"task": "Check the new story", "sources": ["public draft"]}
        self.call("handoff", web, "check", data=brief, ok=False)
        self.review(web)
        review = self.call("handoff", web, "check", data=brief)["run"]
        self.assertNotIn(rule["value"], json.dumps(self.call("resume", review)))
        self.review(review)
        search = self.call("handoff", review, "discovery", data=brief)
        self.assertEqual(search["target"], "discovery")
