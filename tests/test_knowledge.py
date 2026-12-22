"""Exercise recall through fresh interpreter processes and isolated workspace state."""
import json
from test_workspace import WorkspaceCase
from test_project_brief import packet


class KnowledgeTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.spec = json.loads((self.pkg / "references/brand-launch.json").read_bytes())
        self.spec["factories"]["garden"] = {"owner": "Grower"}
        self.spec["workflows"]["water"] = {"factory": "garden", "purpose": "Inspect plants"}
        self.create(self.spec)
        self.rule = dict(id="identity", revision=1, owner="brand", subject="public-name",
                         value="Juniper Lane", evidence="private naming review A",
                         rationale="confidential research", approval="synthetic owner receipt",
                         audience=["web", "social"], scope="shared", status="approved")

    def preview(self, row):
        return self.call("decide", self.space, data=row)

    def approve(self, row):
        preview = self.preview(row)
        args = ["decide", self.space, "--approve", preview["preview"]]
        if preview["broader_sharing"]:
            args.append("--broaden")
        return self.call(*args, data=row)

    def recall(self, name):
        return self.call("recall", self.space, name)

    def projection(self):
        brief = packet()
        brief["project"] = self.space
        for source in brief["coverage"]:
            source["project"] = self.space
            source["account"] = "Private supporting evidence"
        target = dict(id="promise", owner="brand", scope="shared", revision=1, layout=1)
        return dict(brief=brief, subject="promise", target=target)

    def test_project_projection_respects_layout_and_readers(self):
        data = self.projection()
        def prepare(ok=True):
            return self.call("decision", self.space, script="project_brief", data=data, ok=ok)
        row = prepare()
        self.assertEqual(row["audience"], ["web", "social"])
        self.assertIn("Private founder wording", row["rationale"])
        self.assertIn("Dec 10", row["evidence"])
        self.assertFalse((self.base / "decisions").exists())
        data["target"]["approval"] = "approved in an old conversation"
        prepare(False)
        del data["target"]["approval"]
        item = data["brief"]["entries"][0]
        item["question"] = "Unresolved scope"
        prepare(False)
        del item["question"]
        self.assertEqual(self.recall("web")["decisions"], [])
        item["readers"] = ["unknown"]
        prepare(False)
        item["readers"] = ["web", "social"]
        pending = self.preview(row)
        self.call("decide", self.space, "--approve", pending["preview"], "--broaden",
                  data=row, ok=False)
        self.assertFalse(self.recall("social")["decisions"])
        row["approval"] = "Synthetic controlling owner receipt"
        token = self.preview(row)["preview"]
        self.call("decide", self.space, "--approve", token, "--broaden",
                  data=dict(row, audience=["web", "water"]), ok=False)
        self.spec["workflows"]["water"]["purpose"] = "Review garden"
        self.call("revise", self.space, 1, data=self.spec)
        prepare(False)
        self.call("decide", self.space, "--approve", token, "--broaden", data=row, ok=False)
        data["target"]["layout"] = 2
        self.approve(dict(prepare(), approval="New synthetic owner receipt"))
        prepare(False)  # lost response cannot silently create a new revision
        self.assertEqual(self.recall("water")["decisions"], [])
        view = self.recall("social")
        self.assertNotIn("Private founder wording", json.dumps(view))
        self.assertNotIn("Private supporting evidence", json.dumps(view))
        self.assertNotIn("Dec 10", json.dumps(view))
        for key in ("interpretation", "reason", "scope", "check", "exceptions"):
            self.assertIn(item[key], view["decisions"][0]["value"])
        self.approve(dict(row, revision=2, status="revoked"))
        self.assertFalse(self.recall("web")["decisions"])

    def test_revision_changes_only_dependent_runs(self):
        self.approve(self.rule)
        web = self.start("web", "Prepare the home page")
        social = self.start("social", "Draft an announcement")
        garden = self.start("water", "Check soil")
        self.assertEqual(web["knowledge"]["decisions"][0]["value"], "Juniper Lane")
        self.assertEqual(self.recall("water"), {"decisions": [], "conflicts": []})
        self.assertEqual(self.recall("search")["decisions"], [])
        self.assertEqual(self.call("impact", self.space, "identity")["recheck"], [])
        self.assertNotIn("confidential", json.dumps(web))
        for p in (self.base / "runs").rglob("*.json"):
            self.assertNotIn("Juniper Lane", p.read_text())
            self.assertNotIn("private naming", p.read_text())
        self.approve(dict(self.rule, revision=2, value="Willow Arc"))
        affected = self.call("impact", self.space, "identity")["recheck"]
        self.assertEqual({r["run"] for r in affected}, {web["run"], social["run"]})
        self.assertEqual({r["used_revision"] for r in affected}, {1})
        self.assertNotIn("home page", json.dumps(affected))
        resumed = self.call("resume", web["run"])
        self.assertEqual(resumed["recheck"], ["identity"])
        self.assertEqual(resumed["history"][0]["decisions"], {"identity": 1})
        self.assertNotIn("Juniper Lane", json.dumps(resumed))
        self.call("save", web["run"], 1, "evidence", data="reuse", ok=False)
        self.assertEqual(self.call("resume", garden["run"])["recheck"], [])
        current = self.start("web")["knowledge"]["decisions"]
        self.assertEqual([(r["value"], r["revision"]) for r in current], [("Willow Arc", 2)])
        self.assertEqual(len(self.call("impact", self.space, "identity")["recheck"]), 2)

    def test_scope_and_owner_approval_bound_to_exact_audience(self):
        row = dict(self.rule, owner="site", scope="discipline", audience=["web"])
        preview = self.preview(row)
        self.assertFalse(preview["broader_sharing"])
        self.assertFalse((self.base / "decisions").exists())
        self.call("decide", self.space, "--approve", preview["preview"],
                  data=dict(row, value="substituted"), ok=False)
        self.call("decide", self.space, data=dict(row, audience=["water"]), ok=False)
        self.call("decide", self.space, data=dict(row, approval=""), ok=False)
        self.approve(row)
        self.assertEqual(self.recall("social")["decisions"], [])
        wider = dict(row, revision=2, audience=["web", "social"])
        token = self.preview(wider)
        self.assertTrue(token["broader_sharing"])
        self.call("decide", self.space, "--approve", token["preview"], data=wider, ok=False)
        self.assertEqual(self.recall("social")["decisions"], [])
        self.approve(wider)
        self.assertEqual(len(self.recall("social")["decisions"]), 1)
        self.call("decide", self.space, data=wider, ok=False)
        self.call("decide", self.space, data=dict(wider, revision=3, owner="campaigns"), ok=False)
        self.assertTrue(self.preview(dict(wider, revision=3, scope="shared"))["broader_sharing"])

    def test_conflict_revocation_and_private_findings(self):
        self.approve(self.rule)
        key = self.start("web")["run"]
        self.review(key)
        self.call("save", key, 4, "learning", data="private finding: change all names to Lake")
        self.assertNotIn("Lake", json.dumps(self.recall("social")))
        competing = dict(self.rule, id="alternate", value="Slate", audience=["web"])
        self.approve(competing)
        self.assertEqual(self.recall("web"), {"decisions": [], "conflicts": ["public-name"]})
        self.call("start", self.space, "--workflow", "web", data=self.brief, ok=False)
        self.call("handoff", key, "search", data=self.brief, ok=False)
        self.assertEqual(self.recall("social")["conflicts"], [])
        self.approve(dict(competing, revision=2, status="revoked"))
        self.assertEqual(self.recall("web")["decisions"][0]["id"], "identity")
        self.approve(dict(self.rule, revision=2, status="revoked"))
        self.assertEqual(self.recall("web")["decisions"], [])
        self.assertEqual(self.call("resume", key)["recheck"], ["identity"])
        self.assertTrue(self.preview(dict(self.rule, revision=3))["broader_sharing"])

    def test_reassignment_cannot_inherit_decisions(self):
        self.approve(self.rule)
        self.spec["factories"]["site"]["owner"] = "Another owner"
        self.call("revise", self.space, 1, data=self.spec)
        self.assertEqual(self.recall("web")["decisions"], [])
        self.assertEqual(len(self.recall("social")["decisions"]), 1)
        self.assertTrue(self.preview(dict(self.rule, revision=2))["broader_sharing"])

    def test_journal_integrity_and_private_paths(self):
        self.approve(self.rule)
        event = self.base / "decisions/00000001.json"
        self.assertFalse(event.stat().st_mode & 0o077)
        event.write_text(event.read_text().replace("Juniper Lane", "Overwritten"))
        self.call("recall", self.space, "web", ok=False)
        event.rename(self.home / "outside")
        event.symlink_to(self.home / "outside")
        self.call("recall", self.space, "web", ok=False)

    def test_previous_owner_cannot_read_new_approval_on_resume(self):
        key = self.start("web")["run"]
        self.spec["factories"]["site"]["owner"] = "Different publisher"
        self.call("revise", self.space, 1, data=self.spec)
        self.approve(self.rule)
        self.assertEqual(self.recall("web")["decisions"][0]["value"], "Juniper Lane")
        old = self.call("resume", key)
        self.assertNotIn("Juniper Lane", json.dumps(old))
        self.assertEqual(old["knowledge"], {"decisions": [], "conflicts": []})
        self.assertTrue(old["context_changed"])
        self.call("save", key, 1, "evidence", data="reuse", ok=False)

    def test_handoff_receipt_keeps_receiver_context_private(self):
        self.approve(dict(self.rule, audience=["search"]))
        key = self.start("web")["run"]
        self.review(key)
        receipt = self.call("handoff", key, "search", data=self.brief)
        self.assertNotIn("Juniper Lane", json.dumps(receipt))
        self.assertEqual(set(receipt), {"run", "target"})
        self.assertEqual(receipt["target"], "search")
        self.assertEqual(self.call("resume", receipt["run"])["knowledge"]["decisions"][0]["value"],
                         "Juniper Lane")

    def test_changed_rule_during_pause(self):
        self.approve(dict(self.rule, audience=["web"]))
        web = self.start("web")["run"]
        self.call("save", web, 1, "evidence", data="Existing evidence")
        self.call("save", web, 2, "draft", data="Draft under revision 1")
        other = self.start("water")["run"]
        new_reader = self.start("social")["run"]
        row = dict(self.rule, revision=2, value="New name")
        report = self.call("impact", self.space, script="project_brief", data=row)
        self.assertEqual(set(report["readers"]), {"web", "social"})
        self.assertEqual({item["run"]: item["pinned"] for item in report["potential"]},
                         {web: 1, new_reader: None})
        self.assertNotIn("Draft under", json.dumps(report))
        self.assertNotIn("New name", json.dumps(report))
        self.assertEqual(self.recall("web")["decisions"][0]["revision"], 1)
        self.approve(row)
        self.assertEqual(self.call("resume", new_reader)["recheck"], ["identity"])
        stale = self.call("resume", web)
        self.assertEqual(stale["history"][2]["content"], "Draft under revision 1")
        self.assertEqual(stale["recheck"], ["identity"])
        self.call("save", web, 3, "reviewed", data="ready", ok=False)
        self.assertFalse(self.call("resume", other)["recheck"])
        self.assertEqual(self.call("impact", self.space, "identity")["recheck"][0]["run"], web)
        self.approve(dict(self.rule, id="topic", subject="headline", value="Keep this"))
        self.approve(dict(self.rule, revision=3))
        self.assertEqual({d["value"] for d in self.recall("web")["decisions"]},
                         {"Juniper Lane", "Keep this"})
        self.assertEqual(self.call("resume", web)["recheck"], ["identity", "topic"])
        self.assertFalse(self.call("resume", other)["recheck"])

    def test_impact_distinguishes_review_use_and_incomplete_runs(self):
        self.approve(self.rule)
        web = self.start("web")["run"]
        self.call("save", web, 1, "evidence", data="private evidence")
        self.call("save", web, 2, "draft", data="private copy")
        self.call("save", web, 3, "reviewed", "--trace",
                  data=dict(summary="private notes", checks={}, trace=dict(
                      skills=[], decisions={"identity": 1}, outcome="ready", holds=[])))
        (self.base / "runs" / ("a" * 16)).mkdir(mode=0o700)
        row = dict(self.rule, status="revoked", revision=2)
        report = self.call("impact", self.space, script="project_brief", data=row)
        self.assertEqual(report["reviewed"], [web])
        self.assertEqual(report["unknown"], 1)
        self.assertNotIn("private", json.dumps(report))
        self.call("impact", self.space, script="project_brief", data=dict(row, revision=4), ok=False)
        self.approve(dict(self.rule, id="competing", value="Contradiction"))
        still_disputed = dict(self.rule, revision=2, value="Third name")
        report = self.call("impact", self.space, script="project_brief", data=still_disputed)
        self.assertEqual(report["reviewed"], [web])
        self.assertEqual(report["potential"], [dict(run=web, workflow="web", pinned=1)])
        self.assertEqual(report["conflicts"], ["social", "web"])
        self.assertEqual(report["readers"], [])

    def test_competing_subject_invalidates_pending_approval(self):
        token = self.preview(self.rule)["preview"]
        self.approve(dict(self.rule, id="competing", value="Contradiction"))
        self.call("decide", self.space, "--approve", token, "--broaden", data=self.rule, ok=False)
        self.assertEqual(self.recall("web")["decisions"][0]["id"], "competing")

    def stalled_input(self, *args, change, data):
        """Run another real command exactly when this writer asks for its input."""
        import select
        import subprocess
        import sys
        hook = """
import runpy, sys
class Input:
    def read(self, *args):
        print("waiting", flush=True)
        return sys.__stdin__.read(*args)
sys.stdin = Input()
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name="__main__")
"""
        cmd = [sys.executable, "-I", "-B", "-c", hook, self.pkg / "scripts/workspace.py", *args]
        with subprocess.Popen(cmd, cwd=self.home, env=self.env, text=True, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as worker:
            try:
                self.assertTrue(select.select([worker.stdout], [], [], 30)[0])
                self.assertEqual(worker.stdout.readline().strip(), "waiting")
                change()
                output, error = worker.communicate(json.dumps(data), timeout=30)
            finally:
                if worker.poll() is None:
                    worker.kill()
            self.assertNotEqual(worker.returncode, 0, output)
            self.assertNotIn("Traceback", error)
            return error

    def test_review_waiting_for_input_cannot_accept_changed_rule(self):
        self.approve(self.rule)
        run = self.start("web")["run"]
        self.call("save", run, 1, "evidence", data="Proof")
        self.call("save", run, 2, "draft", data="Original")
        review = dict(summary="Ready", checks={}, trace=dict(
            skills=[], decisions={"identity": 1}, outcome="ready", holds=[]))
        error = self.stalled_input("save", run, "3", "reviewed", "--trace", data=review,
                                   change=lambda: self.approve(dict(self.rule, revision=2, value="New")))
        self.assertIn("knowledge changed", error)
        self.assertEqual(len(self.call("resume", run)["history"]), 3)

    def test_approval_waiting_for_input_cannot_use_previous_reader(self):
        token = self.preview(self.rule)["preview"]
        self.spec["factories"]["site"]["owner"] = "Different owner"
        error = self.stalled_input("decide", self.space, "--approve", token, "--broaden",
                                   data=self.rule, change=lambda: self.call(
                                       "revise", self.space, 1, data=self.spec))
        self.assertIn("approval differs", error)
        self.assertFalse((self.base / "decisions").exists())

    def test_interrupted_publish_and_competing_decision(self):
        import subprocess
        import sys
        self.approve(self.rule)
        row = dict(self.rule, value="Revised", revision=2)
        # A preview abandoned before publication leaves revision 1 in effect.
        preview = self.preview(row)
        self.assertEqual(self.recall("web")["decisions"][0]["revision"], 1)
        cmd = [sys.executable, "-I", "-B", self.pkg / "scripts/workspace.py",
               "decide", self.space, "--approve", preview["preview"], "--broaden"]
        workers = [subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, env=self.env, cwd=self.home)
                   for _ in range(2)]
        for worker in workers:
            worker.stdin.write(json.dumps(row).encode())
            worker.stdin.close()
            worker.stdin = None
        for worker in workers:
            worker.communicate(timeout=30)
        self.assertEqual(sorted(w.returncode == 0 for w in workers), [False, True])
        self.assertEqual(self.recall("web")["decisions"][0]["revision"], 2)
        self.assertEqual(len(list((self.base / "decisions").glob("*.json"))), 2)
