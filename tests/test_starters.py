import json

from test_workspace import WorkspaceCase


class StarterTest(WorkspaceCase):
    def run_example(self, *args, ok=True):
        return self.call(*args, script="examples", env=dict(self.env, PATH=""), ok=ok)

    def test_every_example_offline_without_user_state(self):
        results = self.run_example("all")
        self.assertGreaterEqual(set(results), {"essentials", "engineering", "marketing", "business-strategy",
                                       "product-management", "solo-founder", "print-shop", "garden",
                                       "packing", "print-design", "customer-care"})
        for runs in results.values():
            for run in runs:
                self.assertTrue(run["first"]["draft"])
                self.assertTrue(run["simulated_approval"])
                if "hold_reasons" in run["first"]:
                    # Distinct briefs or ledger sessions can have different exceptions.
                    for case in (run["first"], run["later"]):
                        self.assertEqual(case["held"], list(case["hold_reasons"]))
                        self.assertTrue(all(case["hold_reasons"].values()))
                else:
                    self.assertEqual(run["first"]["held"], list(run["later"]["hold_reasons"]))
                self.assertIs(run["needs_permission"]["approval_required"], True)
                self.assertFalse(run["action_authorized"])
        self.assertFalse((self.home / ".rigger").exists())
        self.assertEqual(len(results["solo-founder"]), 4)
        proof, pick, care = results["print-shop"]
        self.assertEqual(proof["first"]["draft"], ["Heron proof two"])
        self.assertEqual(pick["first"]["draft"], ["M blue × 2"])
        self.assertEqual(pick["later"]["hold_reasons"], {"C": "unpaid", "D": "shipped", "E": "cancelled"})
        self.assertIn("14 day", care["first"]["draft"][0])
        self.assertEqual(care["later"]["hold_reasons"]["C"], "request purchase date")

    def test_frost_threshold_includes_four_degrees(self):
        path = self.pkg / "fixtures/garden.json"
        data = json.loads(path.read_bytes())
        for degrees, expected in ((4, ["Cover seedlings in east bed"]), (5, [])):
            with self.subTest(degrees=degrees):
                data["records"][0]["value"] = degrees
                data["expected"] = expected
                path.write_text(json.dumps(data))
                self.assertEqual(self.run_example("garden")[0]["later"]["draft"], expected)

    def test_weather_recomputes_from_both_timestamps_and_frost(self):
        path = self.pkg / "fixtures/garden.json"
        data = json.loads(path.read_bytes())
        def sample():
            path.write_text(json.dumps(data))
            return self.run_example("garden")[0]["later"]
        self.assertIn("stale", sample()["hold_reasons"]["Check west bed"])
        data["records"][1]["observed_at"] = "2026-06-01T09:30:00Z"
        path.write_text(json.dumps(data))
        self.run_example("garden", ok=False)
        data["expected"].append("Check west bed")
        self.assertEqual(sample()["draft"], data["expected"])
        data["expected"] = []
        data["forecast"]["frost"] = False
        self.assertEqual(set(sample()["hold_reasons"].values()), {"no frost forecast"})
        data["forecast"].update(frost=True, observed_at="2026-06-01T09:29:00Z")
        self.assertTrue(all("forecast stale" in v for v in sample()["hold_reasons"].values()))

    def test_combinations_are_selectable_and_reuse_workflows(self):
        for name, count in (("solo-founder", 4), ("print-shop", 3), ("garden", 1)):
            packet = {"choice": {"starters": [name]}, "skills": {"table-reader": "local-reader"},
                      "connections": ["orders", "returns", "proofs", "readings", "feedback",
                                      "checks", "offers", "campaigns"]}
            report = self.call("preview", script="setup", data=packet)
            self.assertEqual(len(report["plans"]), count)
            self.space = self.call("apply", report["digest"], script="setup", data=packet)["workspace"]
            for plan in report["plans"]:
                run = self.start(plan["workflow"], plan["first_task"])
                self.assertEqual(run["selection"]["blueprint"]["id"], plan["id"])
        self.assertEqual(len(self.run_example("marketing", "solo-founder")), 4)
