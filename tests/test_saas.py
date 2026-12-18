import json

from test_workspace import WorkspaceCase


class SaaSTest(WorkspaceCase):
    def demo(self, ok=True):
        return self.call("saas-company", script="examples", env=dict(self.env, PATH=""), ok=ok)

    def test_saas(self):
        self.assertIn("saas-company", self.call("options", script="setup")["starters"])
        result, = self.demo()
        first, later = result["first"], result["later"]
        self.assertTrue(result["simulated"])
        self.assertEqual([e["state"] for e in first["timeline"]], ["failed", "settled"])
        self.assertEqual(first["decision"], "hold")
        self.assertIn("Only one payment", first["reason"])
        self.assertIn("one completed payment", first["draft"][0])
        self.assertEqual(first["next_owner"], "Engineering")
        self.assertTrue(first["handoff"]["question"].endswith("?"))
        self.assertEqual(first["handoff"]["reviewed_facts"],
                         {"order": "order-a", "attempts": 2, "distinct_settlements": 1})
        self.assertIn("distinct", result["simulated_approval"])
        self.assertEqual(later["without_check"]["timeline"], later["timeline"])
        self.assertEqual(later["without_check"]["handoff"]["reviewed_facts"]["order"], "order-b")
        self.assertEqual(later["without_check"]["decision"], "unresolved")
        self.assertEqual(later["decision"], "refund-review")
        self.assertEqual(later["next_owner"], "Billing reviewer")
        self.assertEqual(later["handoff"]["reviewed_facts"]["distinct_settlements"], 2)
        self.assertIn("billing team", later["draft"][0])
        for case in [first, later, *result["other_cases"]]:
            for fragment in ("order-", "evt-", "charge-", "try-", "bank", "log", "private"):
                self.assertNotIn(fragment, case["draft"][0].lower())
            self.assertNotIn("timeline", case["handoff"])
        self.assertTrue(result["needs_permission"]["approval_required"])
        self.assertFalse(result["action_authorized"])
        self.assertFalse((self.home / ".rigger").exists())

    def test_settlements(self):
        path = self.pkg / "fixtures/saas-company.json"
        data = json.loads(path.read_bytes())
        second = data["records"][1]
        a, b = second["events"]
        for events, complete, expected in (
                ([a, a], True, "hold"), ([a, dict(a, event="another")], True, "hold"),
                ([a, dict(b, settlement=a["settlement"])], True, "hold"),
                ([a, dict(b, event=a["event"])], True, "unresolved"),
                ([a, b], False, "unresolved"), ([], True, "unresolved"),
                ([dict(event="pending", attempt="try-c", state="pending")], True, "unresolved"),
                ([dict(event="missing", attempt="try-c", state="settled")], True, "unresolved"),
                ([b, a, b], True, "refund-review")):
            with self.subTest(events=events, complete=complete):
                second.update(events=events, complete=complete)
                data["expected"][1] = expected
                path.write_text(json.dumps(data))
                case = self.demo()[0]["later"]
                self.assertEqual(case["decision"], expected)
                if not events:
                    self.assertIn("complete", case["without_check"]["reason"])
                if expected == "unresolved":
                    self.assertIsNone(case["handoff"]["reviewed_facts"]["distinct_settlements"])
        second["events"][0]["action"] = "refund"
        path.write_text(json.dumps(data))
        self.demo(ok=False)

    def test_preview(self):
        packet = {"choice": {"starters": ["saas-company"]}}
        report = self.call("preview", script="setup", data=packet)
        self.assertEqual(report["missing_required"], ["table-reader"])
        self.assertEqual(report["missing_connections"], ["payment-events"])
        self.assertEqual(report["missing_optional"], ["test-review", "voice-review"])
        self.assertFalse(report["ready"])
        packet.update(skills={"table-reader": "reader"}, connections=["payment-events"])
        ready = self.call("preview", script="setup", data=packet)
        self.assertTrue(ready["ready"])
        self.assertEqual(ready["activations"], [])
        self.assertFalse((self.home / ".rigger").exists())
