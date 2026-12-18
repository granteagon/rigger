"""Scoped inspection through a disposable, offline installation."""
import json

from test_workspace import WorkspaceCase


class InspectionTest(WorkspaceCase):
    def inspect(self, name, *args, catalog=None, ok=True):
        flags = ["--catalog"] if catalog is not None else []
        return self.call("--workflow", name, *args, *flags, script="inventory",
                         env=dict(self.env, PATH=""), data=catalog, ok=ok)

    def view(self, name, **kwargs):
        return self.inspect(name, "--space", self.space, **kwargs)

    def state(self):
        return {p: (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
                for p in self.base.rglob("*")}

    def approve(self, **changes):
        row = dict(id="tone", owner="shop", subject="brand-voice", revision=1,
                   value="Use short sentences.", audience=["pack"], status="approved",
                   approval="private receipt", evidence="private source", scope="shared")
        row.update(changes)
        token = self.call("decide", self.space, data=row)["preview"]
        self.call("decide", self.space, "--approve", token, "--broaden", data=row)

    def studio(self):
        spec = self.simple
        spec["specialists"] = {"voice": "plain", "editor": "/private/tool"}
        spec["factories"]["web"] = {"owner": "Jo", "discipline": "publishing"}
        spec["workflows"]["web"] = {"factory": "web", "purpose": "Write", "specialists": ["voice"]}
        spec["resources"] = {"brief": {"reference": "/private/input", "revision": "2"}}
        spec["workflows"]["pack"].update(specialists=["voice", "editor"], handoffs={"web": "private title"},
            uses={"brief": {"access": "read", "checks": ["facts"]}})
        self.create(spec)
        return spec

    def test_projection(self):
        self.create(self.simple)
        self.assertEqual(self.view("pack")["owner"], "Jess")
        self.studio()
        before = self.state()
        detail = self.view("pack", catalog={"skills": {"voice": "plain"}})
        self.assertNotIn("discipline", detail)
        self.assertEqual(self.view("web")["discipline"], "publishing")
        self.assertEqual(detail["resources"]["brief"]["checks"], ["facts"])
        self.assertEqual(detail["handoffs"], ["web"])
        self.assertEqual(detail["skills"]["voice"]["uses"], ["pack", "web"])
        self.assertEqual(detail["skills"]["voice"]["definition"], "specialists.voice")
        self.assertEqual(detail["skills"]["voice"]["status"], "verified")
        self.assertEqual(detail["skills"]["editor"]["status"], "referenced")
        self.assertNotIn("private", json.dumps(detail))
        self.assertTrue(self.view("web")["warnings"])
        self.assertEqual(self.view("web", catalog={"skills": {}})["skills"]["voice"]["status"], "missing")
        self.assertEqual(before, self.state())

    def test_blueprint(self):
        packet = {"choice": {"starters": ["packing"]}, "skills": {"table-reader": "csv"},
                  "connections": ["orders"]}
        token = self.call("preview", data=packet, script="setup")["digest"]
        self.space = self.call("apply", token, data=packet, script="setup")["workspace"]
        spec = self.call("structure", self.space)["definition"]
        name = next(iter(spec["workflows"]))
        spec["workflows"][name]["purpose"] = "Local purpose"
        self.call("revise", self.space, 1, data=spec)
        detail = self.view(name)
        run = self.start(name)["run"]
        pinned = self.inspect(name, "--run", run)
        self.assertEqual(pinned["blueprint"]["version"], detail["blueprint"]["version"])
        self.assertEqual(pinned["verification"], detail["blueprint"]["verification"])
        self.assertEqual(detail["local_overrides"], ["purpose"])
        self.assertTrue(detail["blueprint"]["verification"])
        self.assertEqual(detail["blueprint"]["version"], spec["blueprints"]["print-orders"]["manifest"]["version"])
        self.assertEqual(detail["skills"]["table-reader"]["requested"], "required")
        self.assertEqual(detail["skills"]["stock-review"]["status"], "missing")

    def test_memory(self):
        self.studio()
        self.approve()
        catalog = {"skills": {"voice": "plain"}, "voice": "Default voice"}
        self.assertEqual(self.view("pack", catalog=catalog)["voice"]["instructions"], ["Use short sentences."])
        other = self.view("web", catalog=catalog)
        self.assertEqual(other["voice"]["instructions"], ["Default voice"])
        self.assertNotIn("short sentences", json.dumps(other))
        self.assertNotIn("private", json.dumps(self.view("pack")))
        self.approve(id="second", value="Conflicting voice")
        detail = self.view("pack", catalog=catalog)
        self.assertEqual(detail["voice"], {"source": "conflict", "instructions": []})
        self.assertNotIn("Conflicting voice", json.dumps(detail))
        self.view("absent", ok=False)

    def reviewed(self, version):
        run = self.start("pack")["run"]
        self.call("save", run, 1, "evidence", data="private evidence")
        self.call("save", run, 2, "draft", data="private draft")
        trace = dict(skills=["voice"], decisions={"tone": version},
                     outcome="held", holds=["missing-proof"])
        packet = dict(summary="private summary", checks={"brief": {"facts": "private check"}}, trace=trace)
        for invalid in (dict(skills=["other"]), dict(decisions={"tone": 99}), dict(holds=[])):
            self.call("save", run, 3, "reviewed", "--trace", data=dict(packet, trace=dict(trace, **invalid)), ok=False)
        self.call("save", run, 3, "reviewed", "--trace", data=packet)
        return run

    def test_trace(self):
        spec = self.studio()
        self.approve()
        legacy = self.start("pack")["run"]
        first = self.reviewed(1)
        child = self.call("handoff", first, "web", data=self.brief)["run"]
        self.assertEqual(self.inspect("pack", "--run", first)["handed_off_to"], ["web"])
        self.assertEqual(self.inspect("web", "--run", child)["received_from"], "pack")
        spec["specialists"]["voice"] = "new-voice"
        self.call("revise", self.space, 1, data=spec)
        self.approve(revision=2, value="New voice")
        second = self.reviewed(2)
        self.call("save", second, 4, "learning", data="private learning")
        before = self.state()
        rows = self.view("pack")["recent_runs"]
        self.assertEqual([r["run"] for r in rows], [second, first, legacy])
        self.assertEqual((rows[0]["status"], rows[0]["outcome"]), ("complete", "held"))
        result = self.inspect("pack", "--run", first, "--compare", second)
        self.assertTrue({"layout", "available_skills", "cited_decisions"} <= set(result["changed"]))
        delta = result["before"]["since_run"]
        self.assertEqual(delta["decisions"], {"tone": {"then": 1, "now": 2}})
        self.assertEqual(delta["skills"], {"voice": {"then": "plain", "now": "new-voice"}})
        self.assertEqual(result["after"]["since_run"]["decisions"], {})
        for n, side in enumerate(("before", "after"), 1):
            row = result[side]
            self.assertEqual(row["layout"], n)
            self.assertEqual(row["cited_decisions"], {"tone": n})
            self.assertEqual(row["available_skills"]["voice"], ["plain", "new-voice"][n-1])
            self.assertIn("editor", row["available_skills"])
            self.assertEqual(row["used_skills"], ["voice"])
            self.assertEqual(row["holds"], ["missing-proof"])
            self.assertEqual(row["reviewed_checks"], {"brief": ["facts"]})
            self.assertEqual(row["outputs"][0], {"checkpoint": 2, "step": "draft"})
        self.assertNotIn("private", json.dumps(result))
        older = self.inspect("pack", "--run", legacy)
        self.assertEqual(older["used_skills"], "unknown")
        self.assertEqual(older["cited_decisions"], "unknown")
        self.assertIn("available", older["warning"])
        self.assertEqual(before, self.state())

    def test_denials(self):
        spec = self.studio()
        self.approve()
        key = self.reviewed(1)
        self.inspect("web", "--run", key, ok=False)
        self.inspect("pack", "--run", key, "--compare", self.start("web")["run"], ok=False)
        self.approve(revision=2, status="revoked")
        self.assertEqual(self.view("pack")["recent_runs"], [])
        self.inspect("pack", "--run", key, ok=False)
        fresh = self.start("pack")["run"]
        self.inspect("pack", "--run", fresh, "--compare", key, ok=False)
        self.call("save", fresh, 1, "evidence", data="checked")
        self.call("save", fresh, 2, "draft", data="private draft")
        artifact = self.base / "runs" / fresh.split("/")[1] / "00000001.json"
        artifact.unlink()
        self.inspect("pack", "--run", fresh, ok=False)
        artifact.symlink_to(artifact.parent / "00000002.json")
        self.inspect("pack", "--run", fresh, ok=False)
        self.assertEqual(self.view("pack")["recent_runs"], [])
        remaining = self.start("pack")["run"]
        spec["factories"]["shop"]["owner"] = "Someone else"
        self.call("revise", self.space, 1, data=spec)
        self.inspect("pack", "--run", remaining, ok=False)
        self.assertEqual(self.view("pack")["recent_runs"], [])

    def test_retired_handoff_and_changed_access(self):
        spec = self.studio()
        self.approve()
        first = self.reviewed(1)
        child = self.call("handoff", first, "web", data=self.brief)["run"]
        spec["workflows"]["pack"]["handoffs"] = {}
        self.call("revise", self.space, 1, data=spec)
        self.assertEqual(self.view("web")["recent_runs"], [])
        self.inspect("web", "--run", child, ok=False)
        self.assertEqual(self.inspect("pack", "--run", first)["handed_off_to"], [])
        del spec["workflows"]["pack"]["uses"]
        self.call("revise", self.space, 2, data=spec)
        self.inspect("pack", "--run", first, ok=False)

    def test_review_without_resources(self):
        self.create(self.simple)
        key = self.start("pack")["run"]
        self.call("save", key, 1, "evidence", data="Checked")
        self.call("save", key, 2, "draft", data="Draft")
        self.call("save", key, 3, "reviewed", "--trace",
                  data=dict(summary="Approved draft", checks={},
                            trace=dict(skills=[], decisions={}, outcome="ready", holds=[])))
        row = self.inspect("pack", "--run", key)
        self.assertEqual(row["used_skills"], [])
        self.assertEqual(row["outcome"], "ready")
        self.assertEqual(row["status"], "reviewed")
