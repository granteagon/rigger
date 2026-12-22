"""Installed workspace journeys with private homes and real, local checkouts."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class WorkspaceCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.pkg = self.home / "installed/rigger"
        shutil.copytree(Path(__file__).resolve().parents[1] / "skills/rigger", self.pkg)
        self.env = {"HOME": str(self.home), "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1"}
        self.brief = {"task": "Prepare a draft", "sources": ["brief"]}
        self.simple = {"name": "Shop", "factories": {"shop": {"owner": "Jess"}},
                       "workflows": {"pack": {"factory": "shop", "purpose": "Prepare orders"}}}

    def call(self, *args, data=None, ok=True, script="workspace", cwd=None, env=None):
        result = subprocess.run([sys.executable, "-I", "-B", self.pkg / "scripts" / (script + ".py"),
                                 *map(str, args)], cwd=cwd or self.home, env=env or self.env,
                                input=data if isinstance(data, str) else json.dumps(data),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        if ok:
            return json.loads(result.stdout)
        self.assertFalse(result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def create(self, spec):
        self.space = self.call("create", data=spec)["workspace"]
        self.base = self.home / ".rigger/workspaces" / self.space
        return self.space

    def repo(self, name):
        root = self.home / name
        subprocess.run(["git", "init", "-q", root], env=self.env, check=True)
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                        "commit", "--allow-empty", "-qm", name], cwd=root, env=self.env, check=True)
        return root, subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root,
                                             env=self.env, text=True).strip()

    def start(self, workflow, task="Make a draft"):
        return self.call("start", self.space, "--workflow", workflow, data=dict(self.brief, task=task))

    def review(self, key, review="Reviewed"):
        self.call("save", key, 1, "evidence", data="Brief checked")
        self.call("save", key, 2, "draft", data="Private working draft")
        return self.call("save", key, 3, "reviewed", data=review)


class ProjectReviewTest(WorkspaceCase):
    def test_project_checks_cannot_reuse_another_obligation(self):
        self.simple["workflows"]["pack"]["checks"] = ["legibility"]
        self.create(self.simple)
        for name in ("promise", "proof"):
            row = dict(id=name, revision=1, owner="shop", subject=name,
                       value="Check " + name, scope="shared", audience=["pack"],
                       status="approved", evidence="interview", approval="fixture")
            token = self.call("decide", self.space, data=row)["preview"]
            self.call("decide", self.space, "--approve", token, "--broaden", data=row)
        east = dict(revision=1, checks=["east"])
        for criteria in (dict(promise=east, proof=east),
                         dict(proof=dict(revision=1, checks=["legibility"]))):
            self.call("start", self.space, "--workflow", "pack", ok=False,
                      data=dict(self.brief, criteria=criteria))
        self.assertFalse(list((self.base / "runs").iterdir()))

    def test_each_placement_needs_its_own_passing_result(self):
        self.simple["workflows"]["pack"]["handoffs"] = {"check": "Approved campaign"}
        self.simple["workflows"]["check"] = dict(factory="shop", purpose="Next draft")
        self.create(self.simple)
        row = dict(id="access", revision=1, owner="shop", subject="promise",
                   value="Each ad explains the obstacle", scope="shared", audience=["pack"],
                   status="approved", evidence="interview", approval="fixture")
        token = self.call("decide", self.space, data=row)["preview"]
        self.call("decide", self.space, "--approve", token, "--broaden", data=row)
        def start(criteria, ok=True):
            return self.call("start", self.space, "--workflow", "pack", ok=ok,
                             data=dict(self.brief, criteria=criteria))
        start({"access": {"revision": 2, "checks": ["east"]}}, False)
        start({"unknown": {"revision": 1, "checks": ["east"]}}, False)
        start({"access": {"revision": 1, "checks": ["east", "east"]}}, False)
        criteria = {"access": {"revision": 1, "checks": ["east", "west"]}}
        key = start(criteria)["run"]
        self.call("save", key, 1, "evidence", data="Inspect two placements")
        self.call("save", key, 2, "draft", data="East shows the obstacle. West omits it.")
        self.call("save", key, 3, "reviewed", data="No trace", ok=False)
        trace = dict(skills=[], decisions={"access": 1}, outcome="ready", holds=[],
                     observations=[dict(check="east", result="pass")])
        def review(ok):
            return self.call("save", key, 3, "reviewed", "--trace", ok=ok,
                             data=dict(summary="East line one. West missing.", checks={}, trace=trace))
        review(False)
        trace["observations"].append(dict(check="west", result="fail"))
        review(False)
        trace.update(outcome="held", holds=["west"], decisions={"access": 2})
        review(False)
        trace["decisions"] = {}
        review(False)
        trace["decisions"] = {"access": 1}
        review(True)
        history = self.call("resume", key)["history"]
        self.assertEqual(history[0]["criteria"], criteria)
        self.assertEqual(history[-1]["trace"]["holds"], ["west"])
        self.call("handoff", key, "check", data=self.brief, ok=False)
        key = start(criteria)["run"]
        self.call("save", key, 1, "evidence", data="Inspect both revisions")
        self.call("save", key, 2, "draft", data="East and West now show the obstacle")
        trace.update(outcome="ready", holds=[])
        trace["observations"][1]["result"] = "pass"
        self.call("save", key, 3, "reviewed", "--trace",
                  data=dict(summary="East line one. West line two.", checks={}, trace=trace))
        self.assertEqual(self.call("handoff", key, "check", data=self.brief)["target"], "check")



class RoutingTest(WorkspaceCase):
    def engineering(self):
        self.ui, self.ui_sha = self.repo("ui")
        self.api, self.api_sha = self.repo("api")
        return {"name": "Engineering",
                "factories": {"components": {"owner": "Design system", "discipline": "engineering"}, "remedy": {"owner": "Quality", "discipline": "engineering"}},
                "resources": {"ui": {"checkout": str(self.ui)}, "api": {"checkout": str(self.api)}},
                "workflows": {
                    "build": {"factory": "components", "purpose": "Build from frames",
                              "uses": {"ui": {"access": "edit", "checks": ["visual"]}}},
                    "fix": {"factory": "remedy", "purpose": "Resolve findings", "uses": {
                        "ui": {"access": "read", "checks": ["inventory"]},
                        "api": {"access": "propose", "checks": ["unit"]}}}}}

    def test_ambiguity_explicit_selection_and_no_unselected_access(self):
        spec = self.engineering()
        space = self.create(spec)
        self.api.rename(self.home / "unavailable")
        self.assertEqual(self.call("start", space, "--resource", "ui"), {"choose": ["build", "fix"]})
        self.assertFalse(list((self.base / "runs").iterdir()))
        self.call("route", space, "--factory", "unknown", ok=False)
        self.call("route", space, "--factory", "components", "--workflow", "fix", ok=False)
        self.assertEqual(self.call("route", space, "--resource", "api")["workflow"], "fix")
        self.call("start", space, "--workflow", "fix", data=self.brief, ok=False)
        chosen = self.call("start", space, "--resource", "api", "--factory", "components", data=self.brief)
        self.assertEqual(chosen["selection"]["workflow"], "build")
        self.assertEqual(set(chosen["selection"]["resources"]), {"ui"})
        self.assertEqual(len(list((self.base / "runs").iterdir())), 1)

    def test_two_checkouts_separate_checks_and_pinned_resume(self):
        spec = self.engineering()
        space = self.create(spec)
        run = self.call("start", space, "--workflow", "fix", data=self.brief,
                        env=dict(self.env, GIT_DIR=str(self.api / ".git")))
        uses = run["selection"]["resources"]
        self.assertEqual([uses[k]["revision"] for k in ("ui", "api")], [self.ui_sha, self.api_sha])
        self.assertNotEqual(self.ui_sha, self.api_sha)
        self.assertEqual([uses[k]["access"] for k in ("ui", "api")], ["read", "propose"])
        key = run["run"]
        self.call("save", key, 1, "evidence", data="UI and API inventory")
        self.call("save", key, 2, "draft", data="Change proposal")
        checks = {"ui": {"inventory": "reviewed"}}
        self.call("save", key, 3, "reviewed", data=dict(summary="pass", checks=checks), ok=False)
        checks["api"] = {"unit": "passed on local fixture"}
        self.call("save", key, 3, "reviewed", data=dict(summary="checked", checks=checks))
        self.assertEqual(self.call("verify", key)["resources"], {"ui": "unchanged", "api": "unchanged"})
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "commit", "--allow-empty", "-qm", "second"], cwd=self.api, env=self.env, check=True)
        self.ui.rename(self.home / "renamed")
        self.assertEqual(self.call("verify", key)["resources"], {"ui": "unavailable", "api": "changed"})
        spec["resources"]["ui"]["checkout"] = str(self.home / "renamed")
        spec["workflows"]["fix"]["uses"]["ui"]["access"] = "edit"
        self.call("revise", space, 1, data=spec)
        self.call("revise", space, 1, data=spec, ok=False)
        again = self.call("resume", key)
        self.assertEqual(again["selection"], run["selection"])
        self.assertEqual(again["history"][-1]["checks"], checks)
        self.assertEqual(again["layout"], 1)
        self.assertEqual(self.start("fix")["selection"]["factory"], "remedy")
        self.assertEqual(self.start("fix")["selection"]["resources"]["ui"]["access"], "edit")

    def test_no_git_and_isolated_spaces(self):
        self.env["PATH"] = ""
        first = self.create(self.simple)
        key = self.start("pack")["run"]
        second = self.create(self.simple)
        self.assertNotEqual(first, second)
        self.call("resume", key.replace(first, second), ok=False)
        self.call("resume", "../outside", ok=False)
        self.assertEqual(self.call("resume", key)["selection"]["resources"], {})
        self.assertTrue(all(not p.stat().st_mode & 0o077 for p in self.base.rglob("*")))

    def test_preview_does_not_adopt_or_merge(self):
        root, sha = self.repo("legacy")
        state = root / ".git/rigger"
        state.mkdir()
        pointer = state / "factory.json"
        pointer.write_text('{"mode":"private","contract_version":2}')
        before = pointer.read_bytes()
        preview = self.call("preview-adoption", cwd=root)
        self.assertEqual(preview["revision"], sha)
        self.assertEqual(before, pointer.read_bytes())
        self.assertFalse((self.home / ".rigger").exists())
        ordinary = self.call("start", script="task", data=dict(self.brief, workflow="Packing"))
        old = self.home / ".rigger/tasks"
        files = {p: p.read_bytes() for p in old.rglob("*") if p.is_file()}
        result = self.call("preview-adoption", "--task", ordinary["factory"]["id"])
        self.assertEqual(result["workflow"], "Packing")
        self.assertEqual(files, {p: p.read_bytes() for p in old.rglob("*") if p.is_file()})
        self.assertFalse((self.home / ".rigger/workspaces").exists())


class StructureTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.brand = json.loads((self.pkg / "references/brand-launch.json").read_bytes())

    def test_simple_and_layered_read_only(self):
        self.assertEqual(self.call("structure")["path"], ["factory", "workflow", "run"])
        self.assertFalse((self.home / ".rigger").exists())
        task = self.call("start", script="task", data=dict(self.brief, workflow="Basil"))
        self.assertEqual(self.call("structure", "--task", task["factory"]["id"])["workflow"], "Basil")
        space = self.create(self.brand)
        view = self.call("structure", space)["definition"]
        self.assertEqual(view, self.brand)
        self.assertEqual(set(view["workflows"]), {"strategy", "naming", "design", "web", "search", "social"})
        self.assertEqual(set(view["specialists"]), {"voice"})
        self.assertFalse(list((self.base / "runs").iterdir()))
        web = self.start("web")["selection"]
        social = self.start("social")["selection"]
        self.assertEqual(web["specialists"], social["specialists"])
        self.assertNotEqual(web["owner"], social["owner"])
        self.assertEqual(web["discipline"], social["discipline"])

    def test_reject_cycles_unknown_roles_and_inherited_permissions(self):
        for changes in [dict(handoffs={"strategy": "loop"}), dict(handoffs={"web": "loop"}),
                        dict(handoffs={"unknown": "draft"}), dict(specialists=["other"])]:
            original = self.brand["workflows"]["web"]
            self.brand["workflows"]["web"] = dict(original, **changes)
            self.call("create", data=self.brand, ok=False)
            self.brand["workflows"]["web"] = original
        self.brand["factories"]["site"]["access"] = "edit"
        self.call("create", data=self.brand, ok=False)
        self.assertFalse((self.home / ".rigger").exists())

    def test_only_reviewed_explicit_handoff_and_no_implicit_grants(self):
        self.brand["resources"] = {"brief": {"reference": "Restricted brief", "revision": "1"}}
        self.brand["workflows"]["web"]["uses"] = {"brief": {"access": "edit", "checks": ["voice"]}}
        self.create(self.brand)
        key = self.start("web")["run"]
        self.call("handoff", key, "search", data=self.brief, ok=False)
        self.review(key, dict(summary="ready", checks={"brief": {"voice": "passed"}}))
        self.call("handoff", key, "social", data=self.brief, ok=False)
        child = self.call("handoff", key, "search", data=self.brief)
        self.assertEqual(set(child), {"run", "target"})
        self.assertEqual(child["run"], self.call("handoff", key, "search", data=self.brief)["run"])
        self.call("handoff", key, "search", data=dict(self.brief, task="different"), ok=False)
        view = self.call("resume", child["run"])
        self.assertEqual(view["selection"]["resources"], {})
        self.assertEqual(view["selection"]["specialists"], {})
        self.assertEqual(view["history"][0]["handoff"]["deliverable"], "Reviewed page draft")
        self.assertNotIn("Private working draft", json.dumps(view))
        self.assertNotIn("Restricted brief", json.dumps(view))

    def test_layout_change_cannot_redirect_or_change_active_work(self):
        space = self.create(self.brand)
        active = self.start("design")
        self.review(active["run"])
        self.brand["workflows"]["design"]["handoffs"] = {"search": "Changed"}
        self.call("revise", space, 1, data=self.brand)
        self.assertEqual(self.call("resume", active["run"])["selection"], active["selection"])
        for target in ("search", "web"):
            self.call("handoff", active["run"], target, data=self.brief, ok=False)
        self.assertEqual(len(list((self.base / "runs").iterdir())), 1)
