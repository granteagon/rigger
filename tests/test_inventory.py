"""Exercise the read-only report through an installed copy in a disposable home."""
import json
from pathlib import Path
import subprocess
import sys

from test_workspace import WorkspaceCase


class InventoryTest(WorkspaceCase):
    def inspect(self, *args, cwd=None, ok=True):
        return self.call("--json", *args, script="inventory", cwd=cwd, ok=ok)

    def render(self, *args, cwd=None):
        return subprocess.check_output(
            [sys.executable, "-I", "-B", self.pkg / "scripts/inventory.py", *args],
            env=self.env, cwd=cwd or self.home, text=True)

    def factory(self, team=False):
        root, _ = self.repo("repo")
        state = root / ".git/rigger"
        (state / "data").mkdir(parents=True)
        base = root / ".agents" if team else state
        folder = base / "skills/ship"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("Deliver. [review](../review/SKILL.md)")
        (folder / "catalog.md").write_text(
            "[review](../review/SKILL.md) ~/.codex/skills/qa/SKILL.md [outside](../../other/SKILL.md)")
        reviewer = folder.parent / "review"
        reviewer.mkdir()
        (reviewer / "SKILL.md").write_text("Internal instructions")
        (reviewer / "catalog.md").write_text("~/.agents/skills/writer/SKILL.md")
        link = reviewer / "space.json"
        link.write_text(json.dumps(dict(workspace=self.space, revision=1)))
        link.chmod(0o600)
        prefix = ".agents/" if team else ""
        (state / "factory.json").write_text(json.dumps({
            "contract_version": 2, "mode": "team" if team else "private", "data_root": "data",
            "delivery_skill": prefix + "skills/ship/SKILL.md",
            "specialist_catalog": prefix + "skills/ship/catalog.md"}))
        return root, reviewer

    def test_empty(self):
        self.env["PATH"] = ""
        report = self.inspect("--all")
        self.assertIsNone(report["repository"])
        self.assertEqual(report["workspaces"], {})
        self.assertEqual(report["tasks"], {})
        self.assertEqual(report["warnings"], [])
        self.assertIn("No verified repository factory", self.render())
        self.assertFalse((self.home / ".rigger").exists())

    def test_library(self):
        bundle = {p.stem: json.loads(p.read_bytes()) for p in
                  (Path(__file__).resolve().parents[1] / "examples/blueprint-template").glob("*.json")}
        preview = self.call("add", script="exchange", data=bundle)
        self.call("add", "--apply", preview["digest"], script="exchange", data=bundle)
        plans = self.inspect()["blueprints"]
        self.assertEqual(set(plans["bundled"]), {p.stem for p in (self.pkg / "blueprints").glob("*.json")})
        self.assertEqual(plans["bundles"]["print-shop"], ["print-design", "packing", "customer-care"])
        self.assertIn("solo-founder", plans["bundles"])
        self.assertEqual(plans["local"]["library"]["version"], "1.0.0")
        self.assertEqual(plans["bundled"]["packing"]["id"], "print-orders")
        self.assertEqual(plans["bundled"]["packing"]["required"], ["table-reader"])
        self.assertEqual(plans["bundled"]["packing"]["optional"], ["stock-review"])
        self.assertIn("library 1.0.0 → library-reminders", self.render())
        self.assertFalse((self.home / ".rigger/workspaces").exists())

    def test_checkout(self):
        other = self.create(self.simple)
        spec = {"name": "Studio", "factories": {"art": {"owner": "Editor", "discipline": "design"}},
                "specialists": {"artist": "private-reader"}, "resources": {"ui": {"checkout": "/missing"}},
                "workflows": {"draw": {"factory": "art", "purpose": "Draw", "specialists": ["artist"],
                                       "uses": {"ui": {"access": "read", "checks": ["private-check"]}},
                                       "handoffs": {"review": "private brief"}},
                              "review": {"factory": "art", "purpose": "Review"}}}
        key = self.create(spec)
        root, reviewer = self.factory()
        self.call("revise", key, 1, data=spec)
        before = {p: p.stat().st_mtime_ns for p in self.home.rglob("*")}
        report = self.inspect(cwd=root)
        self.assertEqual(list(report["workspaces"]), [key])
        self.assertIn("revision 2", report["warnings"][0])
        self.assertEqual(report["repository"], {
            "delivery": "ship", "specialists": ["review"], "contract": 2, "mode": "private",
            "links": {"review": {"workspace": key, "revision": 1}}, "skill_references": ["qa", "writer"]})
        space = report["workspaces"][key]
        self.assertEqual(space["disciplines"], ["design"])
        self.assertEqual(space["factories"]["art"]["workflows"]["draw"], {
            "purpose": "Draw", "specialists": ["artist"], "resources": {"ui": "read"}, "handoffs": ["review"]})
        view = self.render(cwd=root)
        for item in ("Factory · art · Editor", "Roles · artist", "Hands off to → review", "ui (read)"):
            self.assertIn(item, view)
        for item in (other, "/missing", "private-", "private brief", "Internal instructions", str(self.home)):
            self.assertNotIn(item, view + json.dumps(report))
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in self.home.rglob("*")})
        selected = self.inspect("--space", other, cwd=root)
        self.assertEqual(list(selected["workspaces"]), [other])
        self.assertIsNone(selected["repository"])
        (reviewer / "space.json").chmod(0o644)
        self.assertFalse(self.inspect(cwd=root)["workspaces"])
        self.assertIn("Invalid workspace link", self.render(cwd=root))

    def test_team(self):
        self.create(self.simple)
        root, reviewer = self.factory(team=True)
        report = self.inspect(cwd=root)
        self.assertEqual(report["repository"]["specialists"], ["review"])
        self.assertEqual(report["repository"]["skill_references"], ["qa"])
        self.assertFalse(report["workspaces"])
        linked = self.home / "linked"
        subprocess.run(["git", "worktree", "add", "-q", "--detach", linked], cwd=root,
                       env=self.env, check=True)
        self.assertIsNone(self.inspect(cwd=linked)["repository"])
        (reviewer / "SKILL.md").unlink()
        (reviewer / "SKILL.md").symlink_to(self.home / "outside")
        self.assertEqual(self.inspect(cwd=root)["repository"]["specialists"], [])
        pointer = root / ".git/rigger/factory.json"
        info = json.loads(pointer.read_text())
        info["delivery_skill"] = "../other/SKILL.md"
        pointer.write_text(json.dumps(info))
        self.assertIsNone(self.inspect(cwd=root)["repository"])
        self.assertIn("Cannot verify", self.render(cwd=root))

    def test_all(self):
        first = self.create(self.simple)
        packet = {"choice": {"starters": ["packing"]}, "skills": {"table-reader": "private-reader"},
                  "connections": ["orders"]}
        token = self.call("preview", data=packet, script="setup")["digest"]
        second = self.call("apply", token, data=packet, script="setup")["workspace"]
        task = self.call("start", data=dict(self.brief, workflow="Basil"), script="task")
        self.assertFalse(self.inspect()["tasks"])
        self.assertFalse(self.inspect()["workspaces"])
        result = self.inspect("--all")
        self.assertEqual(result["tasks"], {task["factory"]["id"]: "Basil"})
        self.assertEqual(set(result["workspaces"]), {first, second})
        pin = result["workspaces"][second]["factories"]["print-orders"]["blueprint"]
        self.assertEqual(pin, result["blueprints"]["bundled"]["packing"])
        view = self.render("--all")
        self.assertIn("No discipline assigned", view)
        self.assertIn("Blueprint print-orders " + pin["version"], view)
        self.assertNotIn(self.brief["task"], view + json.dumps(result))
        self.assertNotIn("private-reader", view + json.dumps(result))
        self.inspect("--all", "--space", first, ok=False)
        self.inspect("--space", "../other", ok=False)
        bad = self.base.parent / ("w-" + "a" * 16)
        bad.symlink_to(self.base, target_is_directory=True)
        self.assertIn("Cannot verify workspace", self.render("--all"))
        self.assertNotIn(bad.name, self.inspect("--all")["workspaces"])

    def test_personal_references_are_opt_in(self):
        ext = self.home / ".rigger/extensions.md"
        ext.parent.mkdir(mode=0o700)
        ext.write_text("Private words. Route `$rigger plan` to `$planner`. See ~/.codex/skills/qa/SKILL.md")
        ext.chmod(0o600)
        self.assertNotIn("planner", self.render("--all"))
        self.assertEqual(self.inspect("--personal")["personal_references"], ["planner", "qa"])
        self.assertNotIn("Private words", self.render("--personal"))
        ext.chmod(0o666)
        self.assertNotIn("planner", self.render("--personal"))
        self.assertIn("Cannot verify personal extensions", self.render("--personal"))
