"""Exercise project advice from an isolated installation, with no network."""
import json
from pathlib import Path

from test_workspace import WorkspaceCase
from test_project_brief import packet as project_packet


class AdvisorTest(WorkspaceCase):
    project = {"goal": "Start a SaaS", "outcome": "Review duplicate charges", "confirmed": True}
    billing = {"starters": ["saas-company"]}

    def advise(self, data, **kwargs):
        return self.call(script="advisor", data=data, **kwargs)

    def test_advice_and_setup_leave_project_preview_unsaved(self):
        review = self.call("preview", script="project_brief", data=project_packet())
        self.assertIn("Private founder wording", json.dumps(review))
        choice = {"outcome": "Write a launch announcement"}
        advice = self.advise(dict(self.project, choice=choice))
        self.assertEqual(advice["handoff"], {"choice": choice})
        self.advise(dict(self.project, choice=choice, brief=review), ok=False)
        report = self.call("preview", script="setup", data=advice["handoff"])
        self.assertNotIn("Private founder wording", json.dumps(report))
        self.assertFalse((self.home / ".rigger").exists())
        for name in ("advisor", "setup"):
            guide = (self.pkg / "references" / (name + ".md")).read_text()
            self.assertIn("project-knowledge.md", guide)
            self.assertNotIn("Never mine old runs", guide)

    def test_clarify_before_discovery_and_reconfirm_corrections(self):
        # Discovery would fail if it tried to open the catalog.
        (self.pkg / "blueprints/packing.json").write_text("broken")
        for data, stage in [
            ({}, "clarify"),
            ({"goal": "Start a SaaS"}, "clarify"),
            (dict(self.project, confirmed=False, scope=["personal"], choice=self.billing), "confirm"),
            ({"goal": "Start a SaaS", "outcome": "Interview customers"}, "confirm"),
        ]:
            response = self.advise(data)
            self.assertEqual(response["stage"], stage)
            self.assertTrue(response["question"])
            if stage == "confirm":
                self.assertIn(data["outcome"], response["question"])
            self.assertNotIn("blueprints", response)
            self.assertNotIn("preview", response)
        self.assertFalse((self.home / ".rigger").exists())

    def test_only_selected_catalogs_without_skill_bodies_or_links(self):
        root, _ = self.repo("project")
        for directory in (self.home / ".agents/skills/writer", self.home / ".codex/skills/tester",
                          root / ".agents/skills/writer", root / "skills/reader",
                          self.home / "other/skills/hidden"):
            directory.mkdir(parents=True)
            (directory / "SKILL.md").write_text("DO NOT INCLUDE OR EXECUTE")
        (root / "skills/redirect").symlink_to(self.home / "other/skills/hidden")
        (root / ".codex").symlink_to(self.home / ".codex")
        before = {x: x.stat().st_mtime_ns for x in self.home.rglob("*")}
        default = self.advise(self.project, cwd=root)
        self.assertEqual(default["stage"], "discover")
        self.assertEqual(default["skills"], {})
        self.assertIn("solo-founder", default["blueprints"]["bundles"])
        self.assertEqual(default["blueprints"]["bundled"]["saas-company"]["workflow"]["id"],
                         "investigate-charge")
        report = self.advise(dict(self.project, scope=["repository", "personal"]), cwd=root / "skills")
        self.assertEqual(report["skills"], {"personal": ["tester", "writer"],
                                             "repository": ["reader", "writer"]})
        self.assertNotIn("DO NOT INCLUDE", json.dumps(report))
        self.assertNotIn(str(self.home), json.dumps(report))
        self.assertEqual(before, {x: x.stat().st_mtime_ns for x in self.home.rglob("*")})
        absent = self.advise(dict(self.project, scope=["repository"]), env=dict(self.env, PATH=""))
        self.assertTrue(absent["warnings"])
        self.assertNotIn("repository", absent["skills"])

    def test_shortlist_tracks_the_first_outcome_not_the_business_label(self):
        cases = [("Review duplicate charges", "saas-company"),
                 ("Shortlist problems from discovery interviews", "product-management"),
                 ("Plan rehearsals for a chamber orchestra", None)]
        for outcome, expected in cases:
            report = self.advise(dict(self.project, outcome=outcome))
            if expected:
                lead = report["shortlist"][0]
                self.assertEqual((lead["origin"], lead["name"]), ("bundled", expected))
                self.assertTrue(lead["matched"])
            else:
                self.assertFalse(report["shortlist"])
            self.assertNotIn("handoff", report)

    def test_missing_skills_tools_and_optional_gaps(self):
        report = self.advise(dict(self.project, choice=self.billing, tools={
            "payment-events": {"name": "billing-reader", "status": "missing"}}))
        self.assertEqual(report["stage"], "recommend")
        self.assertEqual(report["preview"]["missing_required"], ["table-reader"])
        self.assertEqual(report["preview"]["missing_optional"], ["test-review", "voice-review"])
        self.assertEqual(report["sources"]["payment-events"]["status"], "missing")
        self.assertIn("export", report["sources"]["payment-events"]["next"])
        self.assertFalse(report["preview"]["ready"])
        self.assertNotIn("digest", json.dumps(report))
        self.assertFalse((self.home / ".rigger").exists())

    def test_verified_skill_choices_do_not_grant_access_or_resolve_collisions(self):
        data = dict(self.project, choice=self.billing,
                    personal={"table-reader": "sheet-reader", "voice-review": "editor"},
                    repository={"table-reader": "csv-reader", "test-review": "tester"},
                    tools={"payment-events": {"name": "billing-reader", "status": "available"}})
        report = self.advise(data)
        self.assertEqual(report["choose"]["table-reader"],
                         {"personal": "sheet-reader", "repository": "csv-reader"})
        self.assertEqual(report["preview"]["missing_required"], ["table-reader"])
        self.assertEqual(report["preview"]["missing_connections"], ["payment-events"])
        self.assertEqual(report["preview"]["reused"], {"voice-review": "editor", "test-review": "tester"})
        del data["personal"]["table-reader"]
        data["connections"] = ["payment-events"]
        report = self.advise(data)
        self.assertTrue(report["preview"]["ready"])
        self.assertEqual(report["preview"]["reused"]["table-reader"], "csv-reader")
        self.assertNotIn("digest", json.dumps(report))
        self.assertFalse((self.home / ".rigger").exists())
        packet = report["handoff"]
        self.assertEqual(set(packet), {"choice", "skills", "connections"})
        preview = self.call("preview", script="setup", data=packet)
        self.assertEqual(preview["plans"], report["preview"]["plans"])
        self.assertFalse((self.home / ".rigger").exists())
        key = self.call("apply", preview["digest"], script="setup", data=packet)["workspace"]
        self.assertEqual(self.call("structure", key)["definition"]["specialists"], packet["skills"])

    def test_bundle_structure_and_custom_fallback(self):
        report = self.advise(dict(self.project, choice={"starters": ["solo-founder", "engineering"]},
                                  disciplines={"product-management": "product", "engineering": "product"}))
        self.assertEqual(len(report["structure"]), 4)
        self.assertEqual(report["structure"]["product-management"],
                         {"workflow": "problem-review", "suggested_discipline": "product"})
        self.assertNotIn("saas-company", report["structure"])
        self.assertEqual(report["sources"]["feedback"]["status"], "unknown")
        self.assertNotIn("disciplines", report["handoff"])
        custom = self.advise(dict(self.project, choice={"outcome": self.project["outcome"]}))
        self.assertEqual(custom["structure"]["personal"]["workflow"], "first-task")
        self.assertEqual(custom["preview"]["plans"][0]["purpose"], self.project["outcome"])
        self.assertFalse((self.home / ".rigger").exists())

    def test_library_template_stays_on_exchange_path(self):
        bundle = {p.stem: json.loads(p.read_bytes()) for p in
                  (Path(__file__).resolve().parents[1] / "examples/blueprint-template").glob("*.json")}
        token = self.call("add", script="exchange", data=bundle)["digest"]
        self.call("add", "--apply", token, script="exchange", data=bundle)
        brief = dict(goal="Run a library", outcome="Review late books", confirmed=True)
        discovery = self.advise(dict(brief, outcome="Review overdue loans"))
        self.assertIn("library", discovery["blueprints"]["local"])
        self.assertEqual(discovery["shortlist"][0]["origin"], "local")
        report = self.advise(dict(brief, choice={"local": "library"}))
        self.assertEqual(report["structure"]["library"]["workflow"], "library-reminders")
        self.assertEqual(report["preview"]["missing_connections"], ["loans"])
        self.assertNotIn("digest", json.dumps(report))
        self.assertEqual(report["handoff"], {"local": "library", "inventory": {}})
        self.assertFalse((self.home / ".rigger/workspaces").exists())

    def test_research_is_advisory_and_stale_or_disputed_signals_are_withheld(self):
        observed = {"question": "How often is the table reader installed?", "source": "catalog",
                    "reader": "web", "scope": "one skill", "conflict": "withhold disputed counts",
                    "freshness": {"observed_at": "2026-12-18T12:00:00Z", "max_age_minutes": 60},
                    "state": "observed", "evidence": "Synthetic listing with 1500 installs"}
        research = {"as_of": "2026-12-18T12:30:00Z", "bindings": [
            observed, dict(observed, source="mirror", state="disputed"),
            dict(observed, source="cache", freshness=dict(observed["freshness"], max_age_minutes=10))]}
        report = self.advise(dict(self.project, choice=self.billing, research=research))
        self.assertEqual([row["use"] for row in report["research"]["checks"]], ["proposal", "gap", "gap"])
        self.assertFalse(report["research"]["action_authorized"])
        self.assertEqual(report["preview"]["missing_required"], ["table-reader"])
        self.assertEqual(report["handoff"], {"choice": self.billing})
        self.assertIsNone(self.advise(dict(self.project, choice=self.billing))["research"])

    def test_selected_workspace_conflict_and_custom_source(self):
        key = self.create({"name": "Existing", "factories": {"saas-company": {"owner": "Jess"}},
                           "workflows": {"first": {"factory": "saas-company", "purpose": "Ship"}}})
        report = self.advise(dict(self.project, choice=dict(self.billing, space=key),
                                  personal={"table-reader": "spreadsheet"}))
        self.assertTrue(report["preview"]["conflicts"])
        self.assertFalse(report["preview"]["ready"])
        self.assertIn("conflict", report["sources"]["payment-events"]["next"])
        self.assertEqual(self.call("structure", key)["revision"], 1)
        custom = self.advise(dict(self.project, choice={"outcome": "Sort notes", "space": key}))
        self.assertEqual(custom["sources"]["brief"]["next"], "Use the supplied material.")
        self.assertEqual(custom["handoff"]["choice"]["space"], key)

    def test_no_untrusted_paths_unknown_evidence_or_write_mode(self):
        for bad in ({"confirmed": 1}, {"scope": ["../other"]}, {"apply": True}, {"choice": {}},
                    {"choice": {"starters": ["unknown"]}}, {"choice": {"local": "../somewhere"}},
                    {"choice": self.billing, "external": {"table-reader": "public-repo"}},
                    {"choice": self.billing, "tools": {"payment-events": {"name": "x", "status": "yes"}}},
                    {"choice": self.billing, "disciplines": {"not-selected": "sales"}},
                    {"choice": self.billing, "personal": {"unrelated": "some-skill"}}):
            self.advise({**self.project, **bad}, ok=False)
        self.advise('{"confirmed":true,"confirmed":false}', ok=False)
        self.advise(" " * 262145, ok=False)
        self.assertFalse((self.home / ".rigger").exists())
