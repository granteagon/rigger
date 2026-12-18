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


class TradingTest(TeamCase):
    def test_paper_close(self):
        result, = self.demo("trading-floor")
        first = result["first"]
        a, b = first["lines"]
        self.assertEqual((a["ordered"], a["filled"], a["cancelled"]), (20, 12, 8))
        self.assertEqual([n["status"] for n in a["notices"]], ["counted", "duplicate"])
        self.assertEqual((a["opening"], a["expected_close"], a["blotter"], a["difference"]), (100, 112, 124, -12))
        self.assertEqual(a["quote_status"], "stale")
        self.assertIsNone(a["value_cents"])
        self.assertEqual((b["expected_close"], b["difference"], b["value_cents"]), (35, 0, 7000))
        self.assertEqual([e["issue"] for e in first["draft"]], ["quantity", "valuation"])
        for entry in first["draft"]:
            self.assertEqual(entry["owner"], "Desk reviewer")
            self.assertEqual(entry["instrument"], "paper-oriole")
            self.assertTrue(entry["next_check"])
            self.assertTrue(entry["evidence"])
        self.assertIn("-12", first["draft"][0]["evidence"])
        self.assertIn("5 minutes", first["draft"][1]["evidence"])
        self.assertEqual(result["needs_permission"]["action"], "ledger-signoff")

    def test_execution_ids(self):
        later = self.demo("trading-floor")[0]["later"]
        control, current = later["without_check"]["lines"][0], later["lines"][0]
        self.assertEqual([n["units"] for n in current["notices"]], [7, 7, 7])
        self.assertEqual([n["execution"] for n in control["notices"]], [n["execution"] for n in current["notices"]])
        self.assertEqual([n["status"] for n in current["notices"]], ["counted", "counted", "duplicate"])
        self.assertEqual((control["expected_close"], current["expected_close"]), (133, 126))
        self.assertEqual((control["difference"], current["difference"]), (7, 0))
        conflict = later["lines"][1]
        self.assertIsNone(conflict["expected_close"])
        self.assertIsNone(conflict["value_cents"])
        self.assertEqual(later["held"], ["paper-wren.execution"])
        self.assertIn("fill-e", later["draft"][0]["evidence"])
        self.assertEqual(later["draft"][0]["owner"], "Desk reviewer")

    def test_quote_clock(self):
        row = self.fixture("trading-floor")[0]["positions"][0]
        for stamp, status, amount in (("15:55:00", "current", 39200), ("15:54:59", "stale", None),
                                       ("16:00:01", "future", None), (None, "missing", None)):
            with self.subTest(stamp=stamp):
                row["quote"] = {"observed_at": "2026-06-08T" + stamp + "Z", "price_cents": 350} if stamp else None
                a, b = self.rerun()["first"]["lines"]
                self.assertEqual((a["quote_status"], a["value_cents"]), (status, amount))
                self.assertEqual(a["expected_close"], 112)
                self.assertEqual(b["value_cents"], 7000)

    def test_conflicts_and_unbalanced_order(self):
        a, b = self.fixture("trading-floor")[0]["positions"]
        a["cancelled"] = 7
        self.data["expected"][0][0] = None
        self.assertIn("paper-oriole.balance", self.rerun()["first"]["held"])
        b["fills"][0]["execution"] = "fill-a"
        self.data["expected"][0][1] = None
        result = self.rerun()["first"]
        self.assertIn("paper-oriole.execution", result["held"])
        self.assertIn("paper-lark.execution", result["held"])
        b["fills"][0]["units"] = True
        self.rerun(ok=False)


class CollectionTest(TeamCase):
    starters = {
        "social-media-team": ("voice-review", ["artwork-review"], ["brand-guide", "launch-brief"]),
        "engineering-department": ("test-review", ["contract-review"], ["consumer-contracts", "release-candidates"]),
        "trading-floor": ("table-reader", ["risk-review"], ["paper-blotter", "paper-quotes"]),
        "saas-company": ("table-reader", ["test-review", "voice-review"], ["payment-events"]),
    }

    def test_discovery_and_preview(self):
        choices = self.call("options", script="setup")["starters"]
        together = self.demo(*self.starters)
        for name, result in zip(self.starters, together):
            with self.subTest(name=name):
                self.assertIn(name, choices)
                self.assertEqual(self.demo(name), [result])
                self.assertTrue(result["simulated"])
                self.assertTrue(result["first"]["draft"])
                self.assertTrue(result["first"]["held"])
                self.assertTrue(result["simulated_approval"])
                self.assertTrue(result["later"]["without_check"])
                self.assertTrue(result["human_decision"])
                self.assertTrue(result["needs_permission"]["approval_required"])
                self.assertFalse(result["action_authorized"])
                required, optional, sources = self.starters[name]
                packet = {"choice": {"starters": [name]}}
                missing = self.call("preview", script="setup", data=packet)
                self.assertFalse(missing["ready"])
                self.assertEqual(missing["missing_required"], [required])
                self.assertEqual(missing["missing_optional"], optional)
                self.assertEqual(missing["missing_connections"], sources)
                packet.update(skills={required: "local-reviewer"}, connections=sources)
                preview = self.call("preview", script="setup", data=packet)
                self.assertTrue(preview["ready"])
                self.assertEqual(preview["reused"], packet["skills"])
                self.assertEqual(preview["activations"], [])
                self.assertFalse(self.call("cancel", script="setup")["workspace_changed"])
                self.assertFalse((self.home / ".rigger").exists())

    def test_returning_owner_preview_and_decline(self):
        for name, (required, optional, sources) in self.starters.items():
            with self.subTest(name=name):
                packet = {"choice": {"starters": [name]}, "skills": {required: "default-reader"},
                          "connections": sources}
                preview = self.call("preview", script="setup", data=packet)
                self.space = self.call("apply", preview["digest"], script="setup", data=packet)["workspace"]
                workflow = preview["plans"][0]["workflow"]
                spec = self.call("structure", self.space)["definition"]
                flow = spec["workflows"][workflow]
                flow.update(purpose="Local review", bindings={required: "owner-reader"})
                self.call("revise", self.space, 1, data=spec)
                existing = self.start(workflow)
                packet["choice"]["space"] = self.space
                packet["skills"] = {optional[0]: "new-reviewer"}

                def state():
                    return {p.relative_to(self.home): p.read_bytes()
                            for p in (self.home / ".rigger").rglob("*") if p.is_file()}

                original = state()
                change = self.call("preview", script="setup", data=packet)
                self.assertTrue(change["changed"] and change["ready"])
                self.assertEqual(change["plans"][0]["purpose"], flow["purpose"])
                self.assertEqual(change["plans"][0]["starter_purpose"], preview["plans"][0]["purpose"])
                expected = {required: "owner-reader", optional[0]: "new-reviewer"}
                self.assertEqual(change["plans"][0]["bindings"], expected)
                self.assertEqual(change["reused"], expected)
                self.assertIn(workflow + ".purpose", change["preserved"])
                self.assertIn(workflow + ".bindings." + required, change["preserved"])
                self.assertFalse(self.call("cancel", script="setup")["workspace_changed"])
                self.assertEqual(state(), original)
                # A separate, explicitly confirmed preview must match the next actual run.
                again = self.call("preview", script="setup", data=packet)
                self.call("apply", again["digest"], script="setup", data=packet)
                actual = self.start(workflow)["selection"]
                self.assertEqual(actual["purpose"], again["plans"][0]["purpose"])
                self.assertEqual(actual["specialists"], again["plans"][0]["bindings"])
                self.assertEqual(self.call("resume", existing["run"])["selection"], existing["selection"])

    def test_different_local_readers_for_the_same_role(self):
        packet = {"choice": {"starters": ["saas-company", "trading-floor"]},
                  "skills": {"table-reader": "shared-reader"},
                  "connections": ["payment-events", "paper-blotter", "paper-quotes"]}
        preview = self.call("preview", script="setup", data=packet)
        self.space = self.call("apply", preview["digest"], script="setup", data=packet)["workspace"]
        spec = self.call("structure", self.space)["definition"]
        spec["workflows"]["reconcile-paper"]["bindings"] = {"table-reader": "desk-reader"}
        self.call("revise", self.space, 1, data=spec)
        packet["choice"]["space"] = self.space
        preview = self.call("preview", script="setup", data=packet)
        self.assertTrue(preview["ready"])
        self.assertFalse(preview["changed"])
        self.assertNotIn("table-reader", preview["reused"])
        self.assertEqual([p["bindings"]["table-reader"] for p in preview["plans"]],
                         ["shared-reader", "desk-reader"])

    def test_composition_and_pins(self):
        packet = {"choice": {"starters": ["engineering", "marketing", *self.starters]},
                  "skills": {role: "local-" + role for role, _, _ in self.starters.values()},
                  "connections": ["checks", "campaigns"] + [s for _, _, ids in self.starters.values() for s in ids]}
        preview = self.call("preview", script="setup", data=packet)
        self.assertTrue(preview["ready"])
        self.assertEqual(len(preview["plans"]), 6)
        self.assertEqual(preview["reused"], packet["skills"])
        self.assertFalse((self.home / ".rigger").exists())
        self.space = self.call("apply", preview["digest"], script="setup", data=packet)["workspace"]
        for plan in preview["plans"]:
            start = self.start(plan["workflow"])
            self.assertEqual(start["selection"]["blueprint"]["id"], plan["id"])
            self.assertFalse(start["knowledge"]["decisions"])
            self.assertFalse(start["selection"]["resources"])

    def test_contribution_and_exchange(self):
        for name in self.starters:
            with self.subTest(name=name):
                self.fixture(name)
                manifest = json.loads((self.pkg / "blueprints" / (name + ".json")).read_bytes())
                bundle = dict(manifest=manifest, fixture=self.data)
                preview = self.call("add", script="exchange", data=bundle)
                self.assertEqual(preview["example"], self.demo(name)[0])
                self.assertFalse(preview["workspace_changed"])
                # Review a new submission in a disposable package without its installed entry.
                (self.pkg / "blueprints" / (name + ".json")).unlink()
                folder = self.home / name
                folder.mkdir()
                bundle["credit"] = dict(blueprint=name, version=manifest["version"], author="Test team",
                                        origin="Fictional exercise", terms="Test fixture permission")
                for key, content in bundle.items():
                    (folder / (key + ".json")).write_text(json.dumps(content))
                validated = self.call(folder, script="contribute")
                self.assertTrue(validated["valid"])
                self.assertTrue(validated["review_required"])
                self.assertEqual(validated["example"], preview["example"])
                self.data["records"][0]["action"] = "run a command"
                self.call("add", script="exchange", data=bundle, ok=False)
                self.assertFalse((self.home / ".rigger").exists())

    def test_invalid_fixtures(self):
        for name in self.starters:
            for key, value in (("synthetic", False), ("authority", "act"), ("expected", [])):
                with self.subTest(name=name, key=key):
                    self.fixture(name)
                    saved = self.path.read_bytes()
                    self.data[key] = value
                    self.rerun(ok=False)
                    self.path.write_bytes(saved)
            self.fixture(name)[0]["script"] = "sample"
            self.rerun(ok=False)
