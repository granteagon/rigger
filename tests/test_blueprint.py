"""Run portable starter checks through the installed CLI, without a PATH."""
from copy import deepcopy
import json
from test_workspace import WorkspaceCase


class BlueprintTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        self.pack, self.care = [json.loads((self.pkg / "blueprints" / (name + ".json")).read_bytes())
                               for name in ("packing", "customer-care")]
        self.packet = {"blueprints": [self.pack, self.care],
                       "skills": {"table-reader": "csv-reader"}, "connections": ["orders", "returns"]}

    def blueprint(self, *args, data=None, ok=True):
        return self.call(*args, script="blueprint", data=self.packet if data is None else data, ok=ok)

    def apply(self, *args):
        preview = self.blueprint("preview", *args)
        return self.blueprint("apply", preview["digest"], *args)

    def test_previous_core_starter_stays_pinned_until_opt_in(self):
        core = self.pkg / "core.json"
        installed = core.read_bytes()
        core.write_text(json.dumps(dict(json.loads(installed), version="0.4.0")))
        prior = deepcopy(self.pack)
        prior["version"] = "1.0.0"
        prior["core"]["before"] = "0.5.0"
        self.packet["blueprints"] = [prior]
        self.space = self.apply()["workspace"]
        original = self.start("packing")
        core.write_bytes(installed)
        self.packet["blueprints"] = [self.pack]
        args = ("--space", self.space)
        report = self.blueprint("preview", *args)
        self.assertEqual(report["plans"][0]["from"], "1.0.0")
        self.assertEqual(self.start("packing")["selection"]["blueprint"]["version"], "1.0.0")
        self.apply(*args)
        self.assertEqual(self.start("packing")["selection"]["blueprint"]["version"], self.pack["version"])
        self.assertEqual(self.call("resume", original["run"])["selection"], original["selection"])

    def test_examples_preview_and_explicit_import(self):
        for plan in self.packet["blueprints"]:
            self.assertTrue(self.blueprint("validate", data=plan)["valid"])
        preview = self.blueprint("preview")
        self.assertEqual(preview["reused"], {"table-reader": "csv-reader"})
        self.assertEqual(preview["missing_optional"], ["stock-review", "voice-review"])
        self.assertEqual(preview["activations"], [])
        self.assertEqual(len(preview["plans"]), 2)
        self.assertFalse((self.home / ".rigger").exists())
        self.blueprint("apply", "wrong", ok=False)
        self.assertFalse((self.home / ".rigger").exists())
        space = self.apply()["workspace"]
        base = self.home / ".rigger/workspaces" / space
        self.assertEqual(list((base / "runs").iterdir()), [])
        self.assertEqual({p.name for p in base.iterdir()}, {"runs", "layouts"})
        self.assertEqual(len(list(self.home.iterdir())), 2)
        view = self.call("structure", space)["definition"]
        self.assertEqual(view["specialists"], {"table-reader": "csv-reader"})
        self.assertNotIn("resources", view)
        self.assertEqual(len(view["workflows"]), 2)
        self.assertFalse(self.blueprint("preview", "--space", space)["changed"])
        run = self.call("start", space, "--workflow", "packing", data=self.brief)
        self.assertEqual(run["selection"]["blueprint"]["learning"], self.pack["learning"])
        self.assertEqual(run["selection"]["resources"], {})

    def test_reuse_catalog_and_expose_missing_connections(self):
        self.simple["specialists"] = {"table-reader": "local-reader"}
        space = self.create(self.simple)
        packet = {"blueprints": [self.pack]}
        missing = self.blueprint("preview", data=packet)
        self.assertEqual(missing["missing_required"], ["table-reader"])
        self.assertNotIn("digest", missing)
        conflict = self.blueprint("preview", "--space", space)
        self.assertTrue(conflict["conflicts"])
        self.assertNotIn("digest", conflict)
        reuse = self.blueprint("preview", "--space", space, data=packet)
        self.assertEqual(reuse["reused"], self.simple["specialists"])
        self.assertEqual(reuse["missing_required"], [])
        self.assertEqual(reuse["missing_connections"], ["orders"])
        self.assertFalse(reuse["ready"])
        self.blueprint("apply", "x", "--space", space, data=packet, ok=False)
        self.assertEqual(self.call("structure", space)["revision"], 1)

    def test_conflicts_never_partially_apply(self):
        for update in ({"workflow": self.pack["workflow"]}, {"id": self.pack["id"]},
                       {"sources": {"orders": "Different purpose"}}):
            packet = dict(self.packet, blueprints=[self.pack, dict(self.care, **update)])
            preview = self.blueprint("preview", data=packet)
            self.assertTrue(preview["conflicts"])
            self.assertNotIn("digest", preview)
            self.blueprint("apply", "arbitrary", data=packet, ok=False)
        self.assertFalse((self.home / ".rigger").exists())

    def test_versioned_upgrade_preserves_local_changes_and_active_run(self):
        space = self.apply()["workspace"]
        args = ("--space", space)
        self.space = space
        active = self.start("packing")
        view = self.call("structure", space)["definition"]
        view["workflows"]["packing"]["purpose"] = "Group by pickup window"
        view["factories"]["print-orders"]["owner"] = "Shift lead"
        self.call("revise", space, 1, data=view)
        self.pack.update(version="1.1.0", learning="Propose a duplicate order check.")
        preview = self.blueprint("preview", *args)
        self.assertEqual(preview["preserved"], ["packing.purpose"])
        self.assertEqual(self.apply(*args)["revision"], 3)
        self.blueprint("apply", preview["digest"], *args, ok=False)
        selection = self.start("packing")["selection"]
        self.assertEqual(selection["owner"], "Shift lead")
        self.assertEqual(selection["purpose"], "Group by pickup window")
        self.assertEqual(selection["blueprint"]["learning"], self.pack["learning"])
        self.assertEqual(self.call("resume", active["run"])["selection"], active["selection"])
        self.pack["workflow"]["purpose"] = "Group by shipping zone"
        self.blueprint("preview", *args, ok=False)
        self.pack["version"] = "1.0.1"
        self.blueprint("preview", *args, ok=False)
        self.pack["version"] = "1.2.0"
        conflict = self.blueprint("preview", *args)
        self.assertIn("local and upstream changed: packing.purpose", conflict["conflicts"])
        self.assertNotIn("digest", conflict)
        self.assertEqual(self.call("structure", space)["revision"], 3)

    def test_refuse_unsupported_or_unsafe_input_without_writes(self):
        for change in (dict(schema=True), dict(schema=2), dict(contract=3), dict(version="1.02.0"),
                       dict(core={"min": "2.0.0", "before": "3.0.0"}), dict(visibility="public"),
                       dict(required=["run-shell"]), dict(optional=["../bad"]), dict(hooks=["start"]),
                       dict(permissions=["send"]), dict(dependencies=["remote-installer"]),
                       dict(examples=["password=private-example"]), dict(learning="Bearer private-example"),
                       dict(sources={"daily": "https://private-example.local"}),
                       dict(workflow={"id":"packing", "purpose":"Check", "action":"send"})):
            with self.subTest(change=list(change)):
                item = dict(self.pack, **change)
                error = self.blueprint("validate", data=item, ok=False)
                self.assertNotIn("private-example", error)
                self.blueprint("preview", data=dict(self.packet, blueprints=[self.care, item]), ok=False)
        self.blueprint("validate", data='{"id":"one","id":"two"}', ok=False)
        self.assertFalse((self.home / ".rigger").exists())

    def test_stale_preview_and_local_provenance(self):
        space = self.create(self.simple)
        args = ("--space", space)
        digest = self.blueprint("preview", *args)["digest"]
        self.simple["name"] = "Renamed"
        self.call("revise", space, 1, data=self.simple)
        self.blueprint("apply", digest, *args, ok=False)
        self.apply(*args)
        view = self.call("structure", space)["definition"]
        changed = deepcopy(view)
        changed["blueprints"]["print-orders"]["manifest"]["version"] = "7.0.0"
        self.call("revise", space, 3, data=changed, ok=False)
        self.assertEqual(self.call("structure", space)["definition"], view)

    def test_no_credential_or_executable_dependencies(self):
        for sample in ["sk_" + "live_" + "a" * 24, "Authorization: Basic " + "example==",
                       "rk_" + "test_" + "b" * 16, "access_token = sensitive"]:
            with self.subTest(sample=sample[:3]):
                error = self.blueprint("validate", data=dict(self.pack, examples=[sample]), ok=False)
                self.assertNotIn(sample, error)
        for dependency in ["bash", "post-install", "pre_install", "python3", "node", "powershell", "zsh"]:
            with self.subTest(dependency=dependency):
                self.blueprint("validate", data=dict(self.pack, required=[dependency]), ok=False)
                self.blueprint("preview", data=dict(self.packet, skills={"table-reader": dependency}), ok=False)

    def test_catalog_entry_cannot_override_local_removal(self):
        self.packet["blueprints"] = [self.pack]
        space = self.apply()["workspace"]
        self.space = space
        original = self.start("packing")
        current = self.call("structure", space)["definition"]
        current["workflows"]["packing"]["specialists"] = []
        self.call("revise", space, 1, data=current)
        self.pack["version"] = "1.0.3"
        preview = self.blueprint("preview", "--space", space)
        self.assertFalse(preview["ready"])
        self.assertEqual(preview["missing_required"], ["table-reader"])
        self.assertNotIn("table-reader", preview["reused"])
        self.assertNotIn("digest", preview)
        self.assertEqual(self.call("structure", space)["definition"], current)
        self.call("start", space, "--workflow", "packing", data=self.brief, ok=False)
        selection = self.call("resume", original["run"])["selection"]
        self.assertEqual(selection["blueprint"]["required"], ["table-reader"])
        self.assertEqual(selection["blueprint"]["optional"], ["stock-review"])
