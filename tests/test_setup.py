import json

from test_project_brief import packet as project_packet
from test_workspace import WorkspaceCase


class SetupTest(WorkspaceCase):
    def setup_cli(self, *args, data=None, ok=True):
        return self.call(*args, data={} if data is None else data, script="setup", ok=ok,
                         env=dict(self.env, PATH=""))

    def test_pause_retains_only_the_selected_choice(self):
        review = self.call("preview", script="project_brief", data=project_packet())
        choice = {"outcome": "Prepare a draft"}
        self.setup_cli("pause", data=dict(choice, brief=review), ok=False)
        self.setup_cli("preview", data={"choice": choice, "brief": review}, ok=False)
        draft = self.setup_cli("pause", data=choice)["draft"]
        saved = self.home / ".rigger/setup" / (draft + ".json")
        self.assertEqual(json.loads(saved.read_bytes()), choice)
        self.assertNotIn("Private founder wording", json.dumps(self.setup_cli("resume", draft)))

    def test_skip_cancel_or_preview_without_state(self):
        options = self.setup_cli("options")
        self.assertEqual(options["activation"], {
            "recommended": "conversation", "choices": ["conversation", "explicit", "project"]})
        self.assertIn("packing", options["starters"])
        self.assertIn("one task", options["default"])
        self.assertIn("suggest a setup", options["advisor"])
        for command in ("skip", "cancel"):
            self.assertFalse(self.setup_cli(command)["workspace_changed"])
        for names in (["../packing"], ["packing", "packing"], [], ["unknown"]):
            self.setup_cli("preview", data={"choice": {"starters": names}}, ok=False)
        report = self.setup_cli("preview", data={"choice": {"starters": ["packing"]}})
        self.assertEqual(report["new_skills"], ["table-reader"])
        self.assertEqual(report["missing_connections"], ["orders"])
        self.assertNotIn("digest", report)
        for key in ("privacy", "approvals"):
            self.assertTrue(report[key])
        for key in ("sources", "first_task"):
            self.assertTrue(report["plans"][0][key])
        self.assertFalse((self.home / ".rigger").exists())

    def test_resume_rechecks_and_cancel_disposes_only_the_choice(self):
        choice = {"starters": ["packing"]}
        inventory = {"skills": {"table-reader": "local-reader"}, "connections": ["orders"]}
        self.setup_cli("pause", data=dict(choice, **inventory), ok=False)
        key = self.setup_cli("pause", data=choice)["draft"]
        path = self.home / ".rigger/setup" / (key + ".json")
        self.assertEqual(path.stat().st_mode & 0o077, 0)
        self.assertFalse(self.setup_cli("resume", key)["ready"])
        report = self.setup_cli("resume", key, data=inventory)
        self.assertEqual(report["reused"], inventory["skills"])
        args = ("apply", report["digest"], "--draft", key)
        self.setup_cli(*args, ok=False)
        self.setup_cli("cancel", key)
        self.setup_cli(*args, data=inventory, ok=False)
        self.assertFalse(path.exists())
        self.assertFalse((self.home / ".rigger/workspaces").exists())
        key = self.setup_cli("pause", data=choice)["draft"]
        report = self.setup_cli("resume", key, data=inventory)
        result = self.setup_cli("apply", report["digest"], "--draft", key, data=inventory)
        self.assertEqual(result["revision"], 1)

    def test_relative_home_never_touches_checkout(self):
        self.env["HOME"] = "."
        self.assertIn("absolute home", self.setup_cli("pause", data={"outcome": "Private"}, ok=False))
        for action in ("resume", "cancel"):
            self.assertIn("absolute home", self.setup_cli(action, "a" * 16, ok=False))
        self.assertFalse((self.home / ".rigger").exists())

    def test_free_text_then_optional_discipline(self):
        packet = {"choice": {"outcome": "Make a menu from pantry notes"}}
        report = self.setup_cli("preview", data=packet)
        self.setup_cli("apply", report["digest"], data={"choice": {"outcome": "Changed"}}, ok=False)
        self.space = self.setup_cli("apply", report["digest"], data=packet)["workspace"]
        run = self.start("first-task")
        spec = self.call("structure", self.space)["definition"]
        self.assertEqual(spec["factories"], {"personal": {"owner": "Local owner"}})
        spec["factories"]["personal"]["discipline"] = "home"
        self.call("revise", self.space, 1, data=spec)
        self.assertEqual(self.call("structure", self.space)["definition"], spec)
        old = self.call("resume", run["run"])
        self.assertEqual(old["selection"], run["selection"])
        self.assertTrue(old["context_changed"])
        self.assertIn("reader context changed", self.call("save", run["run"], 1, "evidence",
                                                          data="Notes", ok=False))
        self.assertEqual(self.start("first-task")["selection"]["discipline"], "home")
