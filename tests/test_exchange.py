import json
from pathlib import Path
import shutil
import tempfile

from test_workspace import WorkspaceCase


class ExchangeTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        self.bundle = {p.stem: json.loads(p.read_bytes()) for p in
                       (Path(__file__).resolve().parents[1] / "examples/blueprint-template").glob("*.json")}

    def exchange(self, *args, data=None, ok=True):
        return self.call(*args, data=data if data is not None else {}, script="exchange", ok=ok)

    def accept(self, *args, data=None):
        preview = self.exchange(*args, data=data)
        self.assertIn("diff", preview)
        return self.exchange(*args, "--apply", preview["digest"], data=data)

    def test_library_versions_and_explicit_workspace_adoption(self):
        self.assertEqual(self.exchange("list")["local"], {})
        report = self.exchange("add", data=self.bundle)
        self.assertIn("Book A", report["diff"])
        self.exchange("add", "--apply", "unreviewed", data=self.bundle, ok=False)
        self.exchange("update", data=self.bundle, ok=False)
        self.assertFalse((self.home / ".rigger").exists())
        self.accept("add", data=self.bundle)
        self.exchange("add", data=self.bundle, ok=False)
        self.exchange("update", data=self.bundle, ok=False)
        self.assertEqual(self.exchange("list")["local"], {"library": "1.0.0"})
        self.assertEqual(self.exchange("use", "library")["missing_connections"], ["loans"])
        self.assertFalse((self.home / ".rigger/workspaces").exists())
        inventory = {"connections": ["loans"]}
        self.space = self.accept("use", "library", data=inventory)["workspace"]
        old = self.start("library-reminders")
        spec = self.call("structure", self.space)["definition"]
        spec["workflows"]["library-reminders"]["purpose"] = "Private local edit"
        self.call("revise", self.space, 1, data=spec)
        for item in self.bundle.values():
            item["version"] = "1.1.0"
        update = self.exchange("update", data=self.bundle)
        self.assertIn("1.0.0", update["diff"])
        self.assertIn("1.1.0", update["diff"])
        self.bundle["manifest"]["learning"] = "Review date ambiguity."
        self.exchange("update", "--apply", update["digest"], data=self.bundle, ok=False)
        self.accept("update", data=self.bundle)
        self.assertEqual(self.call("structure", self.space)["definition"], spec)
        self.accept("use", "library", "--space", self.space, data=inventory)
        fresh = self.start("library-reminders")["selection"]
        self.assertEqual(fresh["purpose"], "Private local edit")
        self.assertEqual(fresh["blueprint"]["version"], "1.1.0")
        self.assertEqual(self.call("resume", old["run"])["selection"], old["selection"])
        for item in self.bundle.values():
            item["version"] = "0.9.0"
        self.exchange("update", data=self.bundle, ok=False)

    def test_customized_export_and_clean_offline_recipient(self):
        packet = {"choice": {"starters": ["packing"]}, "skills": {"table-reader": "private-reader"},
                  "connections": ["orders"]}
        token = self.call("preview", data=packet, script="setup")["digest"]
        self.space = self.call("apply", token, data=packet, script="setup")["workspace"]
        self.start("packing", "Private customer and run history")
        spec = self.call("structure", self.space)["definition"]
        args = ("export", self.space, "packing")
        plain = self.accept(*args)
        self.assertEqual(plain["manifest"], spec["blueprints"]["print-orders"]["manifest"])
        self.assertNotIn("private-reader", json.dumps(plain))
        spec["factories"]["print-orders"]["owner"] = "Private owner"
        spec["resources"] = {"private-shop": {"reference": "/Users/private-shop/api_key=leak", "revision": "1"}}
        flow = spec["workflows"]["packing"]
        flow.update(purpose="Private customer notes", uses={"private-shop": {"access": "edit",
                    "checks": ["private-check"]}})
        spec["specialists"]["local"] = "/Users/private-shop/custom"
        flow["specialists"].append("local")
        self.call("revise", self.space, 1, data=spec)
        row = dict(id="shop", owner="print-orders", subject="orders", value="Private decision",
                   scope="shared", audience=["packing"], approval="private owner", status="approved",
                   evidence="private evidence", revision=1)
        token = self.call("decide", self.space, data=row)["preview"]
        self.call("decide", self.space, "--approve", token, "--broaden", data=row)
        blocked = self.exchange(*args)
        self.assertEqual(len(blocked["unresolved"]), 3)
        self.assertNotIn("digest", blocked)
        self.exchange(*args, "--apply", "anything", ok=False)
        edits = {"purpose": "Prepare a pick list for collection", "version": "1.2.0",
                 "questions": ["Which pickup window applies?"], "verification": ["Hold unpaid orders."]}
        preview = self.exchange(*args, data=edits)
        self.assertIn("pickup window", preview["changes"])
        self.call("revise", self.space, 2, data=spec)
        self.exchange(*args, "--apply", preview["digest"], data=edits, ok=False)
        out = self.accept(*args, data=edits)
        for value in (blocked, preview, out):
            serialized = json.dumps(value)
            for marker in ("Private ", "private-", "api_key", "/Users", "leak", self.space):
                self.assertNotIn(marker, serialized)
        self.assertEqual(out["manifest"]["workflow"]["purpose"], edits["purpose"])
        self.assertEqual(out["manifest"]["required"], ["table-reader"])
        with tempfile.TemporaryDirectory() as h:
            self.home = Path(h).resolve()
            self.env["HOME"] = str(self.home)
            self.pkg = self.home / "clean/rigger"
            shutil.copytree(Path(__file__).resolve().parents[1] / "skills/rigger", self.pkg)
            self.accept("add", data=out)
            demo = self.exchange("demo", "print-orders")
            self.assertEqual(demo["first"]["draft"], ["M blue × 2"])
            self.assertFalse(demo["action_authorized"])
            self.assertFalse((self.home / ".rigger/workspaces").exists())
            self.assertEqual(set(self.exchange("use", "print-orders")["missing_connections"]),
                             {"orders", "source-1"})
            self.space = self.accept("use", "print-orders", data={"connections": ["orders", "source-1"],
                                    "skills": {"table-reader": "fresh-reader"}})["workspace"]
            run = self.start("packing")
            self.assertEqual(run["selection"]["purpose"], edits["purpose"])
            self.assertFalse(run["selection"]["resources"])
            self.assertFalse(run["knowledge"]["decisions"])

    def test_upgrade_can_replace_an_incompatible_pin_without_using_it(self):
        # Exercise the same compatibility boundary on every candidate version.
        core = self.pkg / "core.json"
        manifest = json.loads(core.read_bytes())
        core.write_text(json.dumps(dict(manifest, version="1.0.0")))
        self.bundle["manifest"]["core"]["before"] = "1.0.1"
        self.accept("add", data=self.bundle)
        self.assertEqual(self.exchange("demo", "library")["first"]["draft"], ["Book A"])
        core.write_text(json.dumps(dict(manifest, version="1.0.1")))
        self.assertEqual(self.exchange("list")["local"], {"library": "1.0.0"})
        self.exchange("demo", "library", ok=False)
        self.exchange("use", "library", ok=False)
        self.bundle["manifest"]["core"]["before"] = "2.0.0"
        for item in self.bundle.values():
            item["version"] = "1.0.1"
        self.accept("update", data=self.bundle)
        self.assertEqual(self.exchange("demo", "library")["first"]["draft"], ["Book A"])

    def test_export_checks_actual_wire_size_before_approval(self):
        packet = {"choice": {"starters": ["essentials"]}, "connections": ["notes"]}
        token = self.call("preview", data=packet, script="setup")["digest"]
        space = self.call("apply", token, data=packet, script="setup")["workspace"]
        steps = [f"Check {i} " + "x " * 235 for i in range(540)]
        edits = {"version": "1.2.0", "verification": steps}
        while len(json.dumps(edits)) < 261650:
            steps.append(f"Check {len(steps)} " + "x " * 150)
        self.assertLess(len(json.dumps(edits)), 262144)
        self.assertIn("recipient limit", self.exchange("export", space, "shortlist", data=edits, ok=False))

    def test_unpinned_and_unsafe_input(self):
        space = self.create(self.simple)
        args = ("export", space, "pack")
        self.assertNotIn("digest", self.exchange(*args))
        packet = {"template": self.bundle, "purpose": "Review overdue loans", "version": "1.1.0"}
        out = self.accept(*args, data=packet)
        self.assertEqual(out["credit"]["version"], "1.1.0")
        for secret in ("AIza" + "x"*35, "whsec_" + "x"*32, "Basic dXNlcjpwYXNz", "password=canary", "/Users/canary/key", "Bearer canary", "Send canary automatically."):
            error = self.exchange(*args, data=dict(packet, purpose=secret), ok=False)
            self.assertNotIn("canary", error)
            self.assertNotIn(secret, error)
            self.exchange(*args, "--apply", "stale", data=dict(packet, purpose=secret), ok=False)
        self.exchange("add", data=dict(out, runs=[]), ok=False)
        self.exchange("add", data='{"manifest": {}, "manifest": {}}', ok=False)
        self.exchange("demo", "../private", ok=False)
        (self.home / ".rigger/blueprints").symlink_to(self.home)
        self.exchange("add", data=out, ok=False)
        self.exchange("list", ok=False)
