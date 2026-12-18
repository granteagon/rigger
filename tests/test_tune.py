"""Exercise workflow maintenance through an installed copy in a disposable home."""
import json
from pathlib import Path
import subprocess
import sys

from test_workspace import WorkspaceCase


class TuneCase(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        self.spec = {"name": "Studio", "factories": {"studio": {"owner": "Jo"}},
                     "specialists": {"voice": "old-writer"},
                     "workflows": {k: {"factory": "studio", "purpose": k, "specialists": ["voice"]}
                                   for k in ("web", "social")}}
        self.create(self.spec)
        self.edit = dict(workflow="social", setting="binding", role="voice", value="new-writer")

    def tune(self, op, data=None, *flags, ok=True):
        return self.call(op, self.space, *flags, script="tune", data=data, ok=ok)

    def commit(self, packet, op="edit"):
        plan = self.tune(op, packet)
        return self.tune(op, packet, "--approve", plan["digest"])

    def state(self):
        return {p.relative_to(self.base): p.read_bytes() for p in self.base.rglob("*") if p.is_file()}

    def inspect(self, workflow="social"):
        return self.call("--space", self.space, "--workflow", workflow, script="inventory")

    def decide(self, **changes):
        row = dict(id="tone", revision=1, owner="studio", subject="brand-voice",
                   value="Plain", audience=["social"], status="approved", scope="shared",
                   evidence="private example", approval="owner")
        row.update(changes)
        token = self.call("decide", self.space, data=row)["preview"]
        self.call("decide", self.space, "--approve", token, "--broaden", data=row)


class EditTest(TuneCase):
    def test_preview_apply_and_pins(self):
        old = self.start("social")["run"]
        before = self.state()
        report = self.tune("edit", self.edit)
        self.assertEqual(report["affected_readers"], ["social"])
        self.assertEqual(report["shared_uses"], ["web"])
        self.assertEqual(report["active_pinned_runs"], [old])
        self.assertEqual(report["effective_before"], "old-writer")
        self.assertEqual(report["effective_after"], "new-writer")
        self.assertEqual(report["owner"], "Jo")
        self.assertEqual(report["layer"], "workflows.social")
        self.assertEqual(report["change"], self.edit)
        self.tune("edit", dict(self.edit, workflow="web"), "--approve", report["digest"], ok=False)
        self.tune("edit", dict(self.edit, value="../bad"), ok=False)
        self.assertEqual(before, self.state())
        point = self.commit(self.edit)
        self.assertEqual(point["revision"], 2)
        self.tune("edit", self.edit, "--approve", report["digest"], ok=False)
        self.assertEqual(self.call("resume", old)["selection"]["specialists"]["voice"], "old-writer")
        self.assertEqual(self.start("web")["selection"]["specialists"]["voice"], "old-writer")
        self.assertEqual(self.start("social")["selection"]["specialists"]["voice"], "new-writer")
        self.assertEqual(self.inspect()["skills"]["voice"]["uses"], ["social"])
        self.assertEqual(self.inspect()["skills"]["voice"]["definition"], "workflows.social.bindings.voice")
        self.assertEqual(self.inspect("web")["skills"]["voice"]["uses"], ["web"])

    def test_voice_and_checks(self):
        voice = dict(workflow="social", setting="voice", value="Use short sentences.")
        token = self.tune("edit", self.edit)["digest"]
        self.commit(voice)
        self.tune("edit", self.edit, "--approve", token, ok=False)
        self.assertEqual(self.inspect()["voice"]["instructions"], [voice["value"]])
        self.assertEqual(self.start("social")["selection"]["voice"], voice["value"])
        self.assertNotIn("voice", self.start("web")["selection"])
        self.commit(dict(workflow="social", setting="checks", value=["tone"]))
        run = self.start("social")
        self.assertEqual(run["selection"]["checks"], ["tone"])
        key = run["run"]
        self.call("save", key, 1, "evidence", data="checked")
        self.call("save", key, 2, "draft", data="draft")
        self.call("save", key, 3, "reviewed", data="skip", ok=False)
        trace = dict(skills=["voice"], decisions={}, outcome="ready", holds=[])
        packet = dict(summary="review", checks={}, trace=trace)
        self.call("save", key, 3, "reviewed", "--trace", data=packet, ok=False)
        trace.update(observations=[dict(check="tone", result="pass", role="voice")])
        self.call("save", key, 3, "reviewed", "--trace", data=packet)
        self.decide()
        blocked = self.tune("edit", dict(voice, value="Replace"))
        self.assertEqual(blocked["conflicts"], ["brand-voice"])
        self.assertNotIn("digest", blocked)

    def test_scoped_restore_and_revocation(self):
        self.decide()
        first = self.commit(self.edit)["restore_point"]
        second = self.commit(dict(workflow="web", setting="voice", value="Friendly"))["restore_point"]
        self.decide(revision=2, status="revoked")
        self.assertEqual([p["point"] for p in self.tune("points")], [second, first])
        packet = {"point": first}
        before = self.state()
        preview = self.tune("restore", packet)
        self.assertEqual(preview["effective_after"], "old-writer")
        self.assertEqual(before, self.state())
        self.tune("restore", {"point": second}, "--approve", preview["digest"], ok=False)
        self.assertEqual(self.commit(packet, "restore")["revision"], 4)
        self.assertEqual(self.inspect()["skills"]["voice"]["reference"], "old-writer")
        self.assertEqual(self.inspect("web")["voice"]["instructions"], ["Friendly"])
        self.assertEqual(self.inspect()["memory"]["decisions"], [])
        self.assertEqual(len(self.tune("points")), 3)
        self.tune("restore", packet, ok=False)

    def test_conflicting_and_damaged(self):
        first = self.commit(self.edit)["restore_point"]
        second = self.commit(dict(self.edit, value="third"))["restore_point"]
        self.assertIn("setting changed", self.tune("restore", {"point": first}, ok=False))
        path = self.base / "restore-points" / (second + ".json")
        self.assertEqual(path.stat().st_mode & 0o077, 0)
        path.write_text("{}")
        self.assertIn("damaged", self.tune("restore", {"point": second}, ok=False))
        self.assertEqual(self.inspect()["skills"]["voice"]["reference"], "third")

    def test_interruption(self):
        token = self.tune("edit", self.edit)["digest"]
        script = """import json,sys
sys.path.insert(0, sys.argv[1])
import workflow_edits as e
from workspace import space_path
from unittest.mock import patch
base=space_path(sys.argv[2])
plan=e.preview(base, json.load(sys.stdin))
with patch.object(e, sys.argv[4], side_effect=OSError('power loss')):
    try: e.apply(base, plan, sys.argv[3])
    except OSError: sys.exit(0)
    sys.exit(1)
"""
        for operation in ("publish", "configure"):
            subprocess.run([sys.executable, "-I", "-B", "-c", script, self.pkg / "scripts", self.space,
                            token, operation], env=self.env, input=json.dumps(self.edit), text=True, check=True)
            self.assertEqual(self.inspect()["revision"], 1)
            if operation == "publish":
                self.assertEqual(self.tune("points"), [])
            else:
                self.assertIn("blocked", self.tune("points")[0])
                self.tune("restore", {"point": token}, ok=False)
        self.assertEqual(self.tune("edit", self.edit, "--approve", token)["revision"], 2)
        self.assertEqual(len(self.tune("points")), 1)
