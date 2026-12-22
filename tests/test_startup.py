import json

from test_workspace import WorkspaceCase


class StartupTest(WorkspaceCase):
    def test_plugin_identity_only_allowed_as_private_provider(self):
        packet = {"choice": {"starters": ["engineering"]}, "skills": {"test-review": "toolkit:tdd"}}
        preview = self.call("preview", data=packet, script="setup")
        self.assertEqual(preview["reused"], packet["skills"])
        for invalid in ("toolkit:run-shell", ":test", "toolkit:test:other", "toolkit:../test"):
            packet["skills"]["test-review"] = invalid
            self.call("preview", data=packet, script="setup", ok=False)
        self.assertFalse((self.home / ".rigger").exists())

    def profile(self, *args, data=None, ok=True):
        return self.call(*args, data=data or {}, script="profiles", ok=ok)

    def save_profile(self, choices, name="saas-startup", *options):
        args = ("draft", name, *options)
        packet = {"skills": choices}
        digest = self.profile(*args, data=packet)["digest"]
        return self.profile(*args, "--apply", digest, data=packet)

    def test_private_repeat_use_and_task_selection(self):
        skills = {"creative-review": "studio:copy", "motion-review": "playback",
                  "regression-test": "tests:first", "coding-practice": "focus",
                  "acceptance-testing": "qa", "product-priorities": "decide"}
        self.assertIsNone(self.profile("draft", "saas-startup", data={"skills": skills})["previous"])
        self.assertFalse((self.home / ".rigger").exists())
        self.assertEqual(self.save_profile(skills)["revision"], 1)
        self.assertEqual(self.profile("show", "saas-startup")["draft"]["skills"], skills)
        profile = self.home / ".rigger/blueprint-profiles/saas-startup/00000001.json"
        self.assertEqual(profile.stat().st_mode & 0o077, 0)
        for activities, expected in [
                (["ad"], ["studio:copy"]), (["motion"], ["playback"]),
                (["video-ad"], ["studio:copy", "playback"]), ([], []),
                (["code", "regression", "qa"], ["focus", "qa", "tests:first"])]:
            result = self.profile("match", "saas-startup", "--mine",
                                  data={"available": list(skills.values()), "activities": activities})
            self.assertEqual(list(result["skills"].values()), expected)
            self.assertEqual(result["activations"], [])
        packet = {"available": ["studio:copy", "studio:copy"], "activities": ["video-ad"]}
        result = self.profile("match", "saas-startup", "--mine", data=packet)
        self.assertEqual(result["ambiguous"], ["creative-review"])
        self.assertEqual(result["missing"], ["motion-review"])
        packet.update(available=["local"], overrides={"creative-review": "local", "motion-review": None})
        result = self.profile("match", "saas-startup", "--mine", data=packet)
        self.assertEqual(result["skills"], {"creative-review": "local"})
        self.assertEqual(result["missing"], ["motion-review"])
        self.assertEqual(self.profile("show", "saas-startup")["draft"]["skills"], skills)
        self.assertFalse((self.home / ".rigger/workspaces").exists())

    def test_profile_change_and_invalid_inputs(self):
        args = ("draft", "saas-startup")
        first = {"skills": {"motion-review": "cut"}}
        stale = self.profile(*args, data=first)["digest"]
        self.save_profile({"motion-review": "editor"})
        self.profile(*args, "--apply", stale, data=first, ok=False)
        self.assertEqual(self.save_profile(first["skills"])["revision"], 2)
        for invalid in ({"other": "unknown"}, {"motion-review": "tools:shell"},
                        {"motion-review": "file:../reference"}):
            self.profile(*args, data={"skills": invalid}, ok=False)
        for bad in (["ad", "ad"], ["unknown"], "ad"):
            self.profile("match", "saas-startup", data={"activities": bad, "available": []}, ok=False)
        self.profile("show", "../bad", ok=False)
        file = self.pkg / "blueprints/saas-startup.json"
        plan = json.loads(file.read_bytes())
        plan["workflow"]["purpose"] = "Changed purpose"
        file.write_text(json.dumps(plan))
        self.assertIn("changed", self.profile("match", "saas-startup", "--mine",
                                               data={"available": ["cut"]}, ok=False))
        plan["activities"]["ad"]["roles"] = ["undeclared"]
        self.call("validate", script="blueprint", data=plan, ok=False)
        self.assertEqual(self.profile("match", "packing", data={"available": []})["required_gaps"],
                         ["table-reader"])

    def test_portable_example_and_private_adoption(self):
        def exchange(*args, data=None):
            return self.call(*args, data=data or {}, script="exchange")
        starter = "saas-startup"
        example = self.call(starter, script="examples")[0]
        self.assertEqual(example["first"]["draft"][1]["roles"], ["creative-review", "motion-review"])
        self.assertEqual(example["first"]["held"], ["Distribute the ad"])
        self.assertFalse(example["action_authorized"])
        install = exchange("install", starter)
        exchange("install", starter, "--apply", install["digest"])
        skills = {"architecture": "local:designer"}
        self.save_profile(skills, starter, "--local")
        match = self.profile("match", starter, "--mine", "--local", data={"available": ["local:designer"]})
        self.assertEqual(match["skills"], skills)
        packet = {"skills": match["skills"]}
        preview = exchange("use", starter, data=packet)
        self.assertTrue(preview["ready"])
        self.space = exchange("use", starter, "--apply", preview["digest"], data=packet)["workspace"]
        selection = self.start("plan-startup")["selection"]
        self.assertEqual(selection["specialists"], skills)
        self.assertIn("architecture", selection["blueprint"]["activities"])
        report = exchange("share", starter)
        bundle = exchange("share", starter, "--apply", report["digest"])
        self.assertNotIn("local:designer", json.dumps(bundle))
        self.assertIn("architecture", bundle["manifest"]["activities"])
        self.assertTrue(self.call("preview", script="setup",
                                  data={"choice": {"starters": [starter]}})["ready"])

    def test_activity_example_needs_a_match_and_a_held_item(self):
        name = "saas-startup.json"
        plan = json.loads((self.pkg / "blueprints" / name).read_bytes())
        fixture = json.loads((self.pkg / "fixtures" / name).read_bytes())
        for rows, expected in [(fixture["records"][-1:], []),
                               (fixture["records"][:-1], fixture["expected"])]:
            packet = {"manifest": plan, "fixture": dict(fixture, records=rows, expected=expected)}
            self.assertIn("held case", self.call("add", script="exchange", data=packet, ok=False))
        self.assertFalse((self.home / ".rigger").exists())

    def test_uninstall_preserves_profile_until_explicitly_cleared(self):
        name = "saas-startup"
        skills = {"motion-review": "studio:motion"}
        self.save_profile(skills)
        for op in ("install", "uninstall"):
            preview = self.call(op, name, data={}, script="exchange")
            self.call(op, name, "--apply", preview["digest"], data={}, script="exchange")
        args = ("match", name, "--mine")
        packet = {"available": list(skills.values()), "activities": ["motion"]}
        self.assertEqual(self.profile(*args, data=packet)["skills"], skills)
        self.assertEqual(self.save_profile({})["revision"], 2)
        match = self.profile(*args, data=packet)
        self.assertEqual(match["skills"], {})
        self.assertEqual(match["missing"], ["motion-review"])

    def test_unrelated_host_tools_cannot_block_matching(self):
        packet = {"available": ["author", "land-and-deploy", "skill-installer"],
                  "skills": {"marketing-copy": "author"}, "activities": ["copy"]}
        self.assertEqual(self.profile("match", "saas-startup", data=packet)["skills"], packet["skills"])
        packet["skills"]["marketing-copy"] = "land-and-deploy"
        self.profile("match", "saas-startup", data=packet, ok=False)

    def test_approval_is_specific_to_profile_owner(self):
        packet = {"skills": {"architecture": "toolkit:architect"}}
        token = self.profile("draft", "saas-startup", data=packet)["digest"]
        other = self.home / "other"
        other.mkdir()
        self.call("draft", "saas-startup", "--apply", token, data=packet, script="profiles",
                  env=dict(self.env, HOME=str(other)), ok=False)
        self.assertFalse((other / ".rigger").exists())

    def test_legacy_private_reference_stays_opaque(self):
        self.simple["specialists"] = {"reader": "file:private-folder", "review": "tools:review"}
        self.simple["workflows"]["pack"]["specialists"] = ["reader", "review"]
        space = self.create(self.simple)
        flags = ("--space", space, "--workflow", "pack")
        view = self.call(*flags, script="inventory")
        self.assertNotIn("file:private-folder", json.dumps(view))
        self.assertTrue(view["skills"]["reader"]["reference"].startswith("opaque-"))
        self.assertEqual(view["skills"]["review"]["reference"], "tools:review")
        self.call(*flags, "--catalog", script="inventory", data={"skills": self.simple["specialists"]}, ok=False)
        view = self.call(*flags, "--catalog", script="inventory", data={"skills": {"review": "tools:review"}})
        self.assertEqual(view["skills"]["review"]["status"], "verified")
        self.assertNotIn("file:private-folder", json.dumps(view))

    def test_advisor_and_project_override_keep_namespaces(self):
        request = {"goal": "Build a booking tool", "outcome": "Fix double booking", "confirmed": True,
                   "choice": {"starters": ["saas-startup"]}, "personal": {"regression-test": "kit:first"}}
        handoff = self.call(script="advisor", data=request)["handoff"]
        preview = self.call("preview", data=handoff, script="setup")
        space = self.call("apply", preview["digest"], data=handoff, script="setup")["workspace"]
        self.space = space
        old = self.start("plan-startup")
        edit = {"workflow": "plan-startup", "setting": "binding", "role": "regression-test",
                "value": "project:tester"}
        token = self.call("edit", space, data=edit, script="tune")["digest"]
        self.call("edit", space, "--approve", token, data=edit, script="tune")
        current = self.start("plan-startup")
        self.assertEqual(current["selection"]["specialists"]["regression-test"], "project:tester")
        self.assertEqual(self.call("resume", old["run"])["selection"]["specialists"], request["personal"])
        catalog = {"skills": {"project:tester": {"role": "regression-test", "version": "1", "checks": []}}}
        packet = {"runs": {"plan-startup": [current["run"]]}, "catalog": catalog}
        self.assertIn("project:tester", self.call("scope", space, data=packet, script="tune")["skills"])
