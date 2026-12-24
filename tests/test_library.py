"""Consumer library commands exercised as separate processes in private fixture homes."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from test_workspace import WorkspaceCase


class LibraryTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        self.root = self.home / ".rigger"
        self.bundle = {p.stem: json.loads(p.read_bytes()) for p in
                       (Path(__file__).resolve().parents[1] / "examples/blueprint-template").glob("*.json")}

    def exchange(self, *args, data=None, **kwargs):
        return self.call(*args, script="exchange", data={} if data is None else data, **kwargs)

    def apply(self, *args, data=None, **kwargs):
        preview = self.exchange(*args, data=data, **kwargs)
        if args[0] != "use":
            self.assertFalse(preview["workspace_changed"])
        return self.exchange(*args, "--apply", preview["digest"], data=data, **kwargs)

    def test_content_team_preview_install_and_demo(self):
        key = "content-team"
        self.assertIn(key, self.exchange("search", "content team")["bundled"])
        self.assertIn(key, self.call("options", script="setup")["starters"])
        entry = self.exchange("show", key)["blueprints"][0]
        demo = entry["example"]
        self.assertEqual(len(demo["first"]["held"]), 3)
        self.assertEqual(len(demo["first"]["draft"]), 1)
        self.assertTrue(demo["first"]["draft"][0].startswith("Room request v2"))
        self.assertFalse(demo["action_authorized"])
        self.assertEqual(entry["credit"]["version"], entry["manifest"]["version"])
        self.exchange("install", key)
        self.assertFalse(self.root.exists())
        self.apply("install", key)
        self.assertEqual(self.exchange("demo", key), demo)
        self.assertEqual(self.exchange("show", key, "--local")["blueprints"], [entry])
        self.assertFalse(self.exchange("use", key)["ready"])
        plan = entry["manifest"]
        inventory = {"connections": list(plan["sources"]),
                     "skills": {role: "example-" + role for role in plan["required"]}}
        preview = self.exchange("use", key, data=inventory)
        self.assertTrue(preview["ready"])
        self.assertEqual(preview["missing_optional"], ["sales-review"])
        self.assertFalse((self.root / "workspaces").exists())

    def test_discovery_and_install_are_explicit(self):
        found = self.exchange("browse")
        self.assertEqual(found["local"], {})
        self.assertIn("packing", found["bundles"]["print-shop"])
        self.assertEqual(found["bundled"]["packing"]["id"], "print-orders")
        for query in ("TABLE reader", "stock-review", "size and color", "print-orders"):
            hits = self.exchange("search", query)
            self.assertIn("packing", hits["bundled"])
            self.assertIn("print-shop", hits["bundles"])
        self.assertIn("print-shop", self.exchange("search", "print shop")["bundles"])
        self.assertFalse(any(self.exchange("search", "unfindable").values()))
        self.exchange("search", " ", ok=False)
        members = self.exchange("show", "print-shop")["blueprints"]
        self.assertEqual(len(members), len(found["bundles"]["print-shop"]))
        row = self.exchange("show", "packing")["blueprints"][0]
        self.assertIn(row, members)
        self.assertEqual(row["manifest"]["required"], ["table-reader"])
        self.assertEqual(row["manifest"]["optional"], ["stock-review"])
        self.assertIn("orders", row["manifest"]["sources"])
        self.assertEqual(row["example"]["task"], row["manifest"]["examples"][0])
        self.assertEqual(row["example"]["first"]["draft"], ["M blue × 2"])
        self.assertFalse(row["example"]["action_authorized"])
        preview = self.exchange("install", "packing")
        self.assertEqual(preview["id"], "print-orders")
        self.assertIn("table-reader", preview["diff"])
        for key in ("../packing", "print-shop", "unknown"):
            self.exchange("install", key, ok=False)
        self.exchange("install", "packing", "--apply", "wrong", ok=False)
        self.exchange("install", "garden", "--apply", preview["digest"], ok=False)
        self.exchange("show", "print-orders", "--local", ok=False)
        self.assertFalse(self.root.exists())
        self.apply("install", "packing")
        self.assertEqual(self.exchange("show", "print-orders", "--local")["blueprints"], [row])
        self.assertIn("print-orders", self.exchange("search", "table-reader")["local"])
        self.exchange("install", "packing", ok=False)
        self.assertFalse((self.root / "workspaces").exists())

    def test_reviewed_edit_and_share_to_an_empty_home(self):
        self.apply("add", data=self.bundle)
        args = ("edit", "library")
        edits = {"version": "1.1.0", "purpose": "Review overdue items",
                 "verification": ["Hold ambiguous dates."], "learning": "Check ambiguous dates."}
        preview = self.exchange(*args, data=edits)
        self.assertIn("Review overdue items", preview["diff"])
        self.assertIn("Shortlist overdue loans", preview["diff"])
        self.exchange(*args, "--apply", preview["digest"], data=dict(edits, purpose="Changed"), ok=False)
        for invalid in ({"version": "1.2.0"}, dict(edits, version="1.0.0"), dict(edits, bindings={}),
                        dict(edits, purpose="/Users/secret"), dict(edits, purpose="Send mail now")):
            self.exchange(*args, data=invalid, ok=False)
        self.assertEqual(self.exchange("list")["local"], {"library": "1.0.0"})
        stale = self.exchange("share", "library")
        self.apply(*args, data=edits)
        self.exchange("share", "library", "--apply", stale["digest"], ok=False)
        self.assertIn("library", self.exchange("search", "overdue items")["local"])
        self.space = self.apply("use", "library", data={"connections": ["loans"]})["workspace"]
        self.start("library-reminders", "Private history")
        review = self.exchange("share", "library")
        for value in ("Book A", "Example contributor", "Review overdue items", "Hold ambiguous dates."):
            self.assertIn(value, review["diff"])
        self.assertTrue(review["review_required"])
        copy = self.apply("share", "library")
        self.assertEqual(set(copy), {"manifest", "fixture", "credit"})
        self.assertEqual(copy["credit"], dict(self.bundle["credit"], version="1.1.0"))
        self.assertEqual(copy["manifest"]["learning"], edits["learning"])
        for marker in ("Private history", self.space, str(self.home)):
            self.assertNotIn(marker, json.dumps([review, copy]))
        with tempfile.TemporaryDirectory() as recipient:
            env = dict(self.env, HOME=recipient)
            self.apply("add", data=copy, env=env)
            self.assertEqual(self.exchange("demo", "library", env=env)["first"]["draft"], ["Book A"])
            self.exchange("share", "library", "--apply", review["digest"], env=env, ok=False)
            self.assertFalse((Path(recipient) / ".rigger/workspaces").exists())

    def test_removal_preserves_pins_and_invalidates_approvals_after_reinstall(self):
        first = self.exchange("add", data=self.bundle)["digest"]
        self.apply("add", data=self.bundle)
        folder = self.root / "blueprints/library"
        original = (folder / "00000001.json").read_bytes()
        inventory = {"connections": ["loans"]}
        self.space = self.apply("use", "library", data=inventory)["workspace"]
        before = self.call("structure", self.space)
        run = self.start("library-reminders")
        edits = {"version": "1.2.0", "purpose": "Review books"}
        pending = {op: self.exchange(op, "library", data=data)["digest"]
                   for op, data in (("use", inventory), ("edit", edits), ("share", {}), ("uninstall", {}))}
        self.exchange("uninstall", "library", "--apply", pending["share"], ok=False)
        self.assertEqual(len(list(folder.iterdir())), 1)
        removed = self.apply("uninstall", "library")
        self.assertTrue(removed["uninstalled"])
        self.assertTrue(removed["history_retained"])
        self.assertEqual(self.exchange("list")["local"], {})
        self.assertFalse(self.exchange("browse")["local"])
        for op in ("use", "share", "demo", "uninstall", "edit"):
            self.exchange(op, "library", ok=False)
        self.exchange("show", "library", "--local", ok=False)
        self.exchange("add", "--apply", first, data=self.bundle, ok=False)
        self.assertEqual(self.call("structure", self.space), before)
        self.assertEqual(self.call("resume", run["run"])["selection"], run["selection"])
        self.apply("add", data=self.bundle)
        for op, token in pending.items():
            data = {"use": inventory, "edit": edits}.get(op, {})
            self.exchange(op, "library", "--apply", token, data=data, ok=False)
        self.assertEqual((folder / "00000001.json").read_bytes(), original)
        history = self.root / "blueprint-history/library/00000001"
        self.assertEqual((history / "00000001.json").read_bytes(), original)
        self.assertEqual(len(list(folder.iterdir())), 1)
        self.assertEqual(self.exchange("list")["local"], {"library": "1.0.0"})

    def test_starter_activity_search_and_private_provider_stay_separate(self):
        for query in ("video ad", "photographic commercial"):
            self.assertIn("saas-startup", self.exchange("search", query)["bundled"])
        self.apply("install", "saas-startup")
        provider = "example:private-coder"
        self.apply("use", "saas-startup", data={"skills": {"coding-practice": provider}})
        edits = {"version": "1.1.0", "purpose": "Plan a first milestone"}
        self.apply("edit", "saas-startup", data=edits)
        local = self.exchange("show", "saas-startup", "--local")["blueprints"][0]
        bundled = self.exchange("show", "saas-startup")["blueprints"][0]
        self.assertEqual(local["manifest"]["workflow"]["purpose"], edits["purpose"])
        self.assertNotEqual(bundled["manifest"]["workflow"]["purpose"], edits["purpose"])
        copy = self.apply("share", "saas-startup")
        self.assertIn("coding-practice", copy["manifest"]["optional"])
        self.assertNotIn(provider, json.dumps(copy))
        self.assertEqual(copy["manifest"]["activities"], bundled["manifest"]["activities"])

    def test_legacy_reader_survives_removal_and_activity_installs(self):
        self.apply("add", data=self.bundle)
        self.apply("install", "packing")
        self.apply("install", "saas-startup")
        self.apply("uninstall", "library")
        # Core 1.3 reads the latest direct JSON child of each ID. It cannot
        # interpret removal markers, activity manifests or activity fixtures.
        legacy = {}
        for folder in (self.root / "blueprints").iterdir():
            files = sorted(folder.glob("*.json"))
            if files:
                item = json.loads(files[-1].read_bytes())
                self.assertIn("manifest", item)
                self.assertNotIn("activities", item["manifest"])
                self.assertNotEqual(item["fixture"]["rule"], "activity-plan")
                legacy[folder.name] = item["manifest"]["version"]
        self.assertEqual(legacy, {"print-orders": "1.0.2"})
        expected = {"print-orders", "saas-startup"}
        self.assertEqual(set(self.exchange("list")["local"]), expected)
        self.assertEqual(set(self.call("--json", script="inventory")["blueprints"]["local"]), expected)

    def test_legacy_updates_after_an_activity_fork_are_reported(self):
        self.apply("add", data=self.bundle)
        upgrade = deepcopy(self.bundle)
        for item in upgrade.values():
            item["version"] = "1.1.0"
        upgrade["manifest"]["core"]["min"] = "1.4.0"
        upgrade["manifest"]["optional"] = ["date-review"]
        upgrade["manifest"]["activities"] = {"return": {"when": "Check dates.", "roles": ["date-review"]}}
        self.apply("update", data=upgrade)
        self.assertEqual(self.exchange("list")["local"], {"library": "1.1.0"})
        upgrade["manifest"].pop("activities")
        for item in upgrade.values():
            item["version"] = "1.2.0"
        self.apply("update", data=upgrade)
        self.assertEqual(self.apply("share", "library"), upgrade)
        pending = self.exchange("uninstall", "library")["digest"]
        path = self.root / "blueprints/library/00000002.json"
        self.assertFalse(path.exists())
        for item in self.bundle.values():
            item["version"] = "1.0.1"
        path.write_text(json.dumps(self.bundle))
        path.chmod(0o600)
        self.assertIn("conflict", self.exchange("show", "library", "--local", ok=False))
        self.exchange("uninstall", "library", "--apply", pending, ok=False)
        self.assertEqual(json.loads(path.read_bytes()), self.bundle)
        self.assertTrue(self.call("--json", script="inventory")["warnings"])
        self.apply("install", "saas-startup")
        for operation in (("list",), ("browse",), ("search", "video ad")):
            result = self.exchange(*operation)
            self.assertEqual(result["conflicts"], ["library"])
            self.assertEqual(set(result["local"]), {"saas-startup"})
        self.exchange("share", "library", ok=False)
        self.assertEqual(json.loads(path.read_bytes()), self.bundle)

    def test_competing_install_and_removal_archive_exactly_one_copy(self):
        for operation, key in (("install", "packing"), ("uninstall", "print-orders")):
            token = self.exchange(operation, key)["digest"]
            command = [sys.executable, "-I", "-B", self.pkg / "scripts/exchange.py",
                       operation, key, "--apply", token]
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: subprocess.run(command, env=self.env, cwd=self.home,
                                                                  input=b"", capture_output=True), range(2)))
            self.assertEqual(sorted(r.returncode for r in results), [0, 1])
            if operation == "install":
                first = token
                self.assertEqual(len(list((self.root / "blueprints/print-orders").iterdir())), 1)
        self.exchange("install", "packing", "--apply", first, ok=False)
        self.assertFalse((self.root / "blueprints/print-orders").exists())
        self.assertEqual(len(list((self.root / "blueprint-history/print-orders").iterdir())), 1)
        self.assertFalse(self.exchange("list")["local"])
        self.assertIn("packing", self.exchange("list")["installed"])
