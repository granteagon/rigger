"""From a corrected draft to a verified restore, using installed commands only."""
import json
import subprocess
import sys

from test_project_brief import packet
from test_workspace import WorkspaceCase


SOCIAL, WEB, ROLE = "draft-launch", "web-copy", "voice-review"


class MaintenanceJourney(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        # Both Blueprints have the same capability, but different owners and memory.
        social = json.loads((self.pkg / "blueprints/social-media-team.json").read_bytes())
        web = dict(social, id="web-studio", workflow={"id": WEB, "purpose": "Review web copy"},
                   examples=["Review a headline."], verification=["Check the web headline."])
        packet = dict(blueprints=[social, web], skills={ROLE: "old-writer"}, connections=list(social["sources"]))
        token = self.call("preview", script="blueprint", data=packet)["digest"]
        self.space = self.call("apply", token, script="blueprint", data=packet)["workspace"]
        self.base = self.home / ".rigger/workspaces" / self.space
        spec = self.call("structure", self.space)["definition"]
        spec["factories"]["social-media-team"].update(owner="Social lead", discipline="editorial")
        spec["factories"]["web-studio"]["owner"] = "Website lead"
        spec["workflows"][SOCIAL].update(checks=["tone"], handoffs={WEB: "Private headline"})
        spec["workflows"][WEB]["checks"] = ["headline"]
        self.call("revise", self.space, 1, data=spec)
        self.rule("social-tone", SOCIAL, "Use plain words.")
        self.rule("site-tone", WEB, "Confidential house style.")
        self.catalog = {"skills": {
            "old-writer": dict(role=ROLE, version="1", checks=["tone"], rehearsal={}),
            "plain-writer": dict(role=ROLE, version="2", checks=["tone"],
                                 rehearsal={"find": "Utilize", "replace": "Use"})}}
        self.limited = ("--reader", SOCIAL)

    def rule(self, key, workflow, value, revision=1, status="approved"):
        owner = "social-media-team" if workflow == SOCIAL else "web-studio"
        row = dict(id=key, revision=revision, owner=owner, subject="brand-voice", value=value,
                   audience=[workflow], status=status, scope="shared", evidence="Private rationale", approval="Owner")
        preview = self.call("decide", self.space, data=row)
        self.call("decide", self.space, "--approve", preview["preview"], "--broaden", data=row)

    def state(self):
        return {p.relative_to(self.base): p.read_bytes() if p.is_file() else None for p in self.base.rglob("*")}

    def inspect(self, name, *args, ok=True):
        return self.call("--space", self.space, "--workflow", name, *args, script="inventory", ok=ok)

    def tune(self, op, data, *args, ok=True):
        return self.call(op, self.space, *args, script="tune", data=data, ok=ok)

    def record(self, draft, result="fail", name=SOCIAL, key=None, job=None):
        key = key or self.start(name)["run"]
        self.call("save", key, 1, "evidence", data="Private working file")
        self.call("save", key, 2, "draft", data=draft)
        missing = result == "missing-input"
        check = "tone" if name == SOCIAL else "headline"
        obs = dict(check=check, result=result)
        if not missing:
            obs["role"] = ROLE
        trace = dict(skills=[] if missing else [ROLE], decisions={"social-tone" if name == SOCIAL else "site-tone": 1},
                     outcome="held" if missing else "ready", holds=["brief"] if missing else [], observations=[obs])
        if job:
            trace["job"] = job
        self.call("save", key, 3, "reviewed", "--trace", data=dict(summary="Review", trace=trace, checks={}))
        self.call("save", key, 4, "learning", data="Only this run.")
        return key

    def review(self, keys, *flags):
        selection = dict(runs={SOCIAL: keys}, catalog=self.catalog)
        scope = self.tune("scope", selection, *flags)
        return selection, self.tune("review", selection, "--scope", scope["scope"], *flags)

    def example(self, selection, report):
        finding = next(f for f in report["findings"] if f["kind"] == "repeated-failure")
        self.assertEqual(finding["candidates"][0]["id"], "plain-writer")
        return dict(selection=selection, finding=finding["finding"], candidate="plain-writer",
                    fixture={"permitted": True, "synthetic": True,
                             "original": {"input": "Utilize the board.", "expected": "Use the board."},
                             "fresh": {"input": "Utilize the list.", "expected": "Use the list."},
                             "control": {"input": "Open Friday.", "expected": "Open Friday."}})

    def test_project_correction_survives_installed_handoff(self):
        brief = packet()
        brief["project"] = self.space
        for source in brief["coverage"]:
            source["project"] = self.space
        entry = brief["entries"][0]
        entry.update(readers=[SOCIAL], interpretation="Explain once per campaign.",
                     reason="All placements run together.", check="Find one explanation.")

        def publish(revision):
            before = self.state()
            view = self.call("preview", script="project_brief", data=brief)
            self.assertEqual(view["questions"], [])
            target = dict(id="promise", owner="social-media-team", scope="shared",
                          revision=revision, layout=2)
            row = self.call("decision", self.space, script="project_brief",
                            data=dict(brief=brief, subject="promise", target=target))
            row["approval"] = "Synthetic interview confirmation"
            impact = self.call("impact", self.space, script="project_brief", data=row)
            token = self.call("decide", self.space, data=row)["preview"]
            self.assertEqual(before, self.state())
            self.call("decide", self.space, "--approve", token, "--broaden", data=row)
            return impact

        publish(1)
        old = self.start(SOCIAL)["run"]
        other = self.start(WEB)["run"]
        self.call("save", old, 1, "evidence", data="Earlier proof")
        self.call("save", old, 2, "draft", data="Two placements")
        entry.update(interpretation="Explain in each ad.", reason="Ads now run alone.",
                     check="Quote each placement separately.")
        brief["coverage"][0]["revision"] = "Dec 21"
        self.assertEqual([p["run"] for p in publish(2)["potential"]], [old])
        resumed = self.call("resume", old)
        self.assertEqual(resumed["history"][1]["content"], "Earlier proof")
        self.assertEqual(resumed["recheck"], ["promise"])
        self.call("save", old, 3, "reviewed", data="Ready", ok=False)
        self.assertEqual(self.call("resume", other)["recheck"], [])
        self.assertNotIn("Ads now run alone", json.dumps(self.start(WEB)))
        current = self.start(SOCIAL)
        self.assertNotIn("Private founder wording", json.dumps(current))
        rule, = [d for d in current["knowledge"]["decisions"] if d["id"] == "promise"]
        self.assertEqual(rule["revision"], 2)
        for field in ("reason", "interpretation", "exceptions", "check"):
            self.assertIn(entry[field], rule["value"])

    def test_routine_start_stays_local(self):
        # Audit inside the installed process, after the Python interpreter starts.
        probe = """
import runpy, sys
events = []
def audit(event, args):
    if event.startswith(("socket.", "subprocess.", "os.exec", "os.spawn", "os.system")):
        events.append(event)
        raise RuntimeError(event)
sys.addaudithook(audit)
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name="__main__")
assert not events, events
"""
        cmd = [sys.executable, "-I", "-B", "-c", probe, self.pkg / "scripts/workspace.py",
               "start", self.space, "--workflow", SOCIAL]
        result = subprocess.run(cmd, cwd=self.home, env=self.env, input=json.dumps(self.brief),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["knowledge"]["decisions"][0]["id"], "social-tone")

    def test_owner_from_voice_correction_to_restore(self):
        first = self.record("Utilize the board.")
        second = self.record("Utilize the list.")
        missing = self.record("Awaiting the brief.", "missing-input")
        sibling = self.record("Site headline", "pass", WEB)
        prior = self.state()
        social, web = self.inspect(SOCIAL), self.inspect(WEB)
        self.assertEqual((social["factory"], social["discipline"], social["owner"]),
                         ("social-media-team", "editorial", "Social lead"))
        self.assertNotIn("discipline", web)
        self.assertEqual((web["factory"], web["owner"]), ("web-studio", "Website lead"))
        for view, rule, check in ((social, "Use plain words.", "tone"), (web, "Confidential house style.", "headline")):
            self.assertEqual(view["blueprint"]["id"], view["factory"])
            self.assertEqual(view["blueprint"]["version"], "1.0.0")
            self.assertEqual(view["workflow_checks"], [check])
            self.assertEqual(view["skills"][ROLE]["uses"], [SOCIAL, WEB])
            self.assertEqual(view["voice"]["instructions"], [rule])
            self.assertEqual([r["value"] for r in view["memory"]["decisions"]], [rule])
        old = self.inspect(SOCIAL, "--run", first)
        self.assertEqual(old["used_skills"], [ROLE])
        self.assertEqual(old["cited_decisions"], {"social-tone": 1})
        self.assertEqual(old["available_skills"][ROLE], "old-writer")
        self.assertEqual(old["observations"][0]["result"], "fail")
        weak, sparse = self.review([first])
        single, = sparse["findings"]
        self.assertEqual(single["kind"], "inconclusive")
        self.assertFalse(single["candidates"])
        self.assertEqual(prior, self.state())
        self.tune("dismiss", weak, "--scope", sparse["scope"], "--finding", single["finding"])
        self.assertFalse(self.review([first])[1]["findings"])
        before = self.state()
        selection, report = self.review([first, second, missing])
        findings = {r["kind"]: r for r in report["findings"]}
        self.assertEqual(findings["missing-input"]["evidence"], [missing])
        self.assertEqual(set(findings["repeated-failure"]["evidence"]), {first, second})
        trial = self.example(selection, report)
        flags = ("--scope", report["scope"])
        result = self.tune("trial", trial, *flags)
        self.assertEqual(result["measured"]["corrections_needed"], {"baseline": 2, "candidate": 0})
        self.assertEqual(result["measured"]["cases"]["control"]["candidate"]["output"], "Open Friday.")
        plan = result["adoption"]
        self.assertEqual(plan["affected_readers"], [SOCIAL])
        self.assertEqual(plan["shared_uses"], [WEB])
        self.assertEqual((plan["effective_before"], plan["effective_after"]), ("old-writer", "plain-writer"))
        for invalid in (report["scope"], trial["finding"]):
            self.tune("trial", trial, *flags, "--approve", invalid, ok=False)
        self.assertEqual(before, self.state())
        committed = self.tune("trial", trial, *flags, "--approve", plan["digest"])
        self.assertEqual(committed["revision"], 3)
        self.tune("trial", trial, *flags, "--approve", plan["digest"], ok=False)
        changed = self.inspect(SOCIAL, "--run", first)
        self.assertEqual(changed["available_skills"], old["available_skills"])
        self.assertEqual(changed["since_run"]["skills"][ROLE], {"then": "old-writer", "now": "plain-writer"})
        self.assertEqual(changed["since_run"]["revision"], 3)
        self.assertEqual(self.inspect(WEB, "--run", sibling)["since_run"]["skills"], {})
        point = committed["restore_point"]
        for value, outcome in (("pass", "met"), ("fail", "regression")):
            key = self.record("Use the schedule." if value == "pass" else "Utilize the rota.", value)
            observed = self.tune("followup", dict(workflow=SOCIAL, run=key, point=point))
            self.assertEqual(observed["outcome"], outcome)
        self.assertEqual(observed["restore_point"], point)
        self.assertEqual(self.inspect(SOCIAL)["skills"][ROLE]["reference"], "plain-writer")
        self.rule("social-tone", SOCIAL, "Use plain words.", 2, "revoked")
        self.inspect(SOCIAL, "--run", first, ok=False)
        restore = {"point": point}
        before_restore = self.state()
        confirmation = self.tune("restore", restore)
        self.tune("restore", restore, "--approve", point, ok=False)
        self.assertEqual(before_restore, self.state())
        self.assertEqual(self.tune("restore", restore, "--approve", confirmation["digest"])["revision"], 4)
        restored = self.state()
        self.assertTrue(all(restored[k] == v for k, v in before_restore.items()))
        self.assertFalse(self.inspect(SOCIAL)["memory"]["decisions"])
        self.inspect(SOCIAL, "--run", key, ok=False)
        self.assertEqual(self.inspect(WEB)["memory"], web["memory"])
        self.assertEqual(self.inspect(WEB, "--run", sibling)["available_skills"][ROLE], "old-writer")
        for name in (SOCIAL, WEB):
            self.assertEqual(self.start(name)["selection"]["specialists"][ROLE], "old-writer")

    def test_reader_matches_catalog_without_disclosing_sibling_installation(self):
        # Web can see the approved catalog entry, but cannot tell that Social uses it.
        runs = [self.record("Approved title", "pass", WEB, job=SOCIAL) for _ in range(2)]
        packet = dict(runs={WEB: runs}, catalog={"blueprints": ["social-media-team"]})
        for flags, expected in (((), "no-blueprint-match"), (("--reader", WEB), "blueprint-match")):
            scope = self.tune("scope", packet, *flags)["scope"]
            report = self.tune("review", packet, "--scope", scope, *flags)
            finding, = report["findings"]
            self.assertEqual(finding["kind"], expected)

    def test_reader_cannot_expand_or_write(self):
        a, b = self.record("Utilize the board."), self.record("Utilize the list.")
        child = self.call("handoff", a, WEB, data=self.brief)["run"]
        self.record("Hidden title", "pass", WEB, key=child)
        gap = self.record("Waiting for sources.", "missing-input")
        self.assertEqual(self.inspect(SOCIAL, "--run", a)["handed_off_to"], [WEB])
        before = self.state()
        view = self.inspect(SOCIAL, *self.limited)
        self.assertEqual(view["skills"][ROLE]["uses"], [SOCIAL])
        self.assertNotIn("edit", view)
        self.assertEqual(view["voice"]["instructions"], ["Use plain words."])
        detail = self.inspect(SOCIAL, "--run", a, "--compare", b, *self.limited)
        self.assertEqual(detail["before"]["cited_decisions"], {"social-tone": 1})
        inbound = self.inspect(WEB, "--run", child, "--reader", WEB)
        self.assertNotIn(SOCIAL, json.dumps(inbound))
        for extra in (("--run", child), ("--run", a, "--compare", child), ("--reader", WEB)):
            self.inspect(SOCIAL, *self.limited, *extra, ok=False)
        self.inspect(WEB, *self.limited, ok=False)
        self.inspect(SOCIAL, "--reader", "", ok=False)
        self.call("--space", self.space, "--personal", *self.limited, script="inventory", ok=False)
        self.call("--all", *self.limited, script="inventory", ok=False)
        keys = [a, child, b, gap]
        selection, owner = self.review(keys)
        _, limited = self.review(keys, *self.limited)
        self.assertNotEqual(owner["scope"], limited["scope"])
        self.assertEqual(set(limited["included"][SOCIAL]), {a, b, gap})
        self.assertEqual(len(limited["excluded"]), 1)
        self.assertEqual({r["kind"] for r in limited["findings"]}, {"missing-input", "repeated-failure"})
        trial = self.example(selection, limited)
        flags = ("--scope", limited["scope"])
        result = self.tune("trial", trial, *flags, *self.limited)
        self.assertEqual(result["judgment"], "improved")
        self.assertNotIn("adoption", result)
        exposed = json.dumps([view, detail, limited, result])
        for forbidden in (WEB, "Website lead", "web-studio", "Private headline", "site-tone", "Confidential",
                          "Private rationale", "Hidden title", child, "Private working file"):
            self.assertNotIn(forbidden, exposed)
        self.tune("scope", dict(runs={WEB: [child]}), *self.limited, ok=False)
        self.tune("scope", selection, *self.limited, "--reader", WEB, ok=False)
        self.tune("review", selection, *flags, ok=False)
        self.tune("trial", trial, "--scope", owner["scope"], ok=False)
        token = self.tune("trial", self.example(selection, owner), "--scope", owner["scope"])["adoption"]["digest"]
        self.tune("trial", trial, *flags, *self.limited, "--approve", token, ok=False)
        self.tune("dismiss", selection, *flags, "--finding", trial["finding"], *self.limited, ok=False)
        for op in ("points", "edit", "restore", "followup"):
            self.tune(op, {"point": token}, *self.limited, ok=False)
        self.assertEqual(before, self.state())
        self.rule("social-tone", SOCIAL, "Use plain words.", 2, "revoked")
        self.tune("trial", trial, *flags, *self.limited, ok=False)
        self.inspect(SOCIAL, "--run", a, *self.limited, ok=False)
        self.assertFalse(self.inspect(SOCIAL, *self.limited)["recent_runs"])
        _, unavailable = self.review(keys, *self.limited)
        self.assertFalse(unavailable["findings"])
        self.assertTrue(all(key not in json.dumps(unavailable) for key in keys))
