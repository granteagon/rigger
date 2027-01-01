"""Exercise the installed intake helper across processes with synthetic owner messages."""
import json
from test_workspace import WorkspaceCase


def item(summary, route="execute", priority=2, **options):
    return {"from": ["a"], "summary": summary, "route": route, "owner": "Foreman",
            "priority": priority, "why": "Demo approaching", "next": "Check before demo", **options}


def message(name, **items):
    return {"id": name, "units": {"a": "Owner request"}, "items": items}


class IntakeTest(WorkspaceCase):
    def intake(self, *args, scope="personal", **kw):
        return self.call(scope, *args, script="intake", **kw)

    def advance(self, index, key, op, ok=True, **fields):
        return self.intake("advance", index, data={"op": op, "key": key,
                            "evidence": "Reviewed fixture", **fields}, ok=ok)

    def test_demo_receipt_and_source_coverage(self):
        # Redacted regression. One observation can require multiple actions.
        brief = message("tour",
                        modal=item("Repair heating QR dialog", priority=1),
                        cue=item("Make interactive code look clickable", "refine"),
                        arrows=item("Arrow default with design exceptions", "decide"),
                        wrong=item("Pump record links to coffee", priority=1),
                        audit=item("Verify every destination", "investigate", priority=1),
                        release=item("Propose release safeguards", "refine", after=["audit"]),
                        login=item("Verify Microsoft sign-in before drafting copy", "investigate"),
                        demo=item("Enterprise demos planned", "remember"),
                        executive=item("Ask leadership about readiness", "consult", uses=["demo"]),
                        lead=item("Owner confirms genuine lead", "remember"),
                        network=item("Industrial contacts reported", "remember"),
                        market=item("Assess data centers as a hypothesis", "consult", priority=3))
        brief["units"] = dict(a="QR behavior, cue and rule", b="Bad example and prevention",
                              c="Enterprise demos and sign-in", d="Lead and market", e="Thanks")
        for label, group in zip("bcd", (("wrong", "audit", "release"), ("login", "demo", "executive"),
                                        ("lead", "network", "market"))):
            for k in group:
                brief["items"][k]["from"] = [label]
        self.intake("capture", 0, data=brief, ok=False)
        self.assertFalse((self.home / ".rigger").exists())
        brief["ignored"] = {"e": "Greeting"}
        result = self.intake("capture", 0, data=brief)
        self.assertEqual(len(result["items"]), 12)
        self.assertEqual(result["ready"], ["audit", "modal", "wrong", "cue", "executive", "login", "market"])
        self.assertEqual(result["items"]["release"]["waiting"], ["audit"])
        self.assertEqual(list(self.intake("inbox")["items"]), ["arrows"])
        self.assertEqual(len(self.intake("open-loops")["items"]), 9)
        self.assertEqual(self.intake("loose-ends"), self.intake("open-loops"))
        self.assertEqual(self.intake("receipt", "tour")["receipt"]["brief"], brief)
        self.assertEqual(self.intake("capture", 0, data=brief), result)
        self.intake("capture", 1, data=dict(brief, units={"a": "Changed"}), ok=False)
        for key in ["release", "arrows", "lead"]:
            self.advance(1, key, "claim", ok=False)
        self.advance(1, "audit", "claim")
        self.assertIn("release", self.advance(2, "audit", "done")["ready"])

    def test_read_only_and_capture_only(self):
        for command in ("inspect", "open-loops", "inbox", "reconcile"):
            self.assertEqual(self.intake(command)["index"], 0)
        self.intake("receipt", "missing", ok=False)
        self.assertFalse((self.home / ".rigger").exists())
        self.intake("capture", 0, data=message("first", buy=item("Draft a quote")))
        draft = message("later", buy=item("Cancel", change="withdraw"), mail=item("Draft letter"))
        result = self.intake("capture-only", 1, data=draft)
        self.assertFalse(result["ready"])
        self.assertEqual(self.intake("inspect")["ready"], ["buy"])
        self.assertIn("later", self.intake("inbox")["pending"])
        self.advance(2, "mail", "claim", ok=False)
        self.intake("adopt", 2, "later", data={}, ok=False)
        self.assertEqual(self.intake("adopt", 2, "later", data={"evidence": "Owner confirmed"})["ready"],
                         ["mail"])
        self.assertFalse(self.intake("inbox")["pending"])
        self.intake("adopt", 3, "later", data={"evidence": "Again"}, ok=False)
        self.intake("capture-only", 3, data=message("idea", x=item("Draft")))
        self.intake("dismiss", 4, "idea", data={"evidence": "Owner declined"})
        self.assertNotIn("x", self.intake("inspect")["items"])
        self.assertFalse(self.intake("inbox")["pending"])

    def test_views_preserve_existing_records_and_do_not_restart_work(self):
        self.intake("capture", 0, data=message("jobs", proofs=item("Review proofs"),
                                              sale=item("Run a sale?", "decide")))
        self.advance(1, "proofs", "claim")
        self.intake("capture-only", 2, data=message("delivery", paper=item("Check delivery")))

        def snapshot():
            return {p: (p.read_bytes(), p.stat().st_mtime_ns)
                    for p in (self.home / ".rigger").rglob("*") if p.is_file()}

        before = snapshot()
        self.assertTrue(before)
        for view, expected in (("inbox", {"sale"}), ("open-loops", {"sale", "proofs"}),
                               ("reconcile", {"proofs"})):
            result = self.intake(view)
            self.assertEqual(set(result["items"]), expected)
            self.assertIn("delivery", result["pending"])
            self.assertNotIn("ready", result)
            self.assertEqual(snapshot(), before)

    def test_retry_and_real_child_after_interruption(self):
        brief = message("slips", pack=item("Draft slips"), verify=item("Check destination"))
        self.intake("capture", 0, data=brief)
        self.advance(1, "pack", "done", ok=False)
        self.advance(1, "pack", "claim")
        child = self.call("start", data={"workflow": "Packing", "task": "Draft slips",
                                         "sources": ["Paid orders"]}, script="task")["run"]
        self.advance(2, "pack", "link", run=child)
        self.advance(3, "pack", "link", run="another", ok=False)
        repeat = self.intake("capture", 0, data=brief)
        self.assertEqual(repeat["ready"], ["verify"])
        self.assertEqual(self.intake("reconcile")["items"]["pack"]["run"], child)
        self.advance(3, "pack", "claim", ok=False)
        self.intake("capture", 3, data=message("cancel", pack=item("Stop", change="withdraw")), ok=False)
        self.advance(3, "pack", "hold", next="Wait for payment record")
        self.assertEqual(self.intake("inbox")["items"]["pack"]["next"], "Wait for payment record")
        self.assertEqual(self.intake("inspect")["ready"], ["verify"])
        self.advance(4, "pack", "resume", next="Continue confirmed child")
        self.advance(5, "pack", "claim")
        for i, (step, value) in enumerate([("evidence", "One paid order"), ("draft", "One slip"),
                                            ("reviewed", "Matched quantity"), ("learning", "No change")], 1):
            self.call("save", child, i, step, data=value, script="task")
        self.assertFalse(self.call("resume", child, script="task")["next"])
        self.advance(6, "pack", "done", evidence="", ok=False)
        self.advance(6, "pack", "done", evidence="Reviewed one slip")
        self.assertEqual(list(self.intake("open-loops")["items"]), ["verify"])
        again = self.intake("capture", 7, data=message("again", pack=item("Same", change="repeat")))
        self.assertFalse(again["ready"])
        self.assertEqual(again["items"]["pack"]["run"], child)
        self.assertEqual(again["items"]["pack"]["evidence"], "Reviewed one slip")

    def test_revision_impact_and_withdrawal(self):
        first = message("style", color=item("Old color", "remember"),
                        page=item("Draft", uses=["color"]), proof=item("Review", after=["page"]),
                        other=item("Unrelated"), future=item("Later", "defer"))
        self.intake("capture", 0, data=first)
        self.advance(1, "page", "claim")
        self.advance(2, "page", "done")
        self.intake("capture", 3, data=message("edit", color=item("Green", "remember", change="replace")))
        current = self.intake("inspect")
        self.assertNotIn("Old color", json.dumps(current))
        self.assertEqual(current["ready"], ["other"])
        self.assertEqual(current["items"]["page"]["recheck"], ["color"])
        self.assertEqual(current["items"]["proof"]["recheck"], ["page"])
        self.assertEqual(set(self.intake("reconcile")["items"]), {"page", "proof"})
        self.assertIn("page", self.intake("open-loops")["items"])
        self.advance(4, "proof", "claim", ok=False)
        self.intake("capture", 4, data=message("stop", color=item("Retire", "remember", change="withdraw")))
        self.assertNotIn("color", self.intake("inspect")["items"])
        original = self.intake("receipt", "style")
        self.assertEqual(original["items"]["color"]["status"], "withdrawn")
        self.assertEqual(original["receipt"]["brief"], first)
        self.assertEqual(list(self.intake("inbox")["items"]), ["future"])
        self.intake("capture", 5, data=message("again", color=item("Old", "remember", change="repeat")),
                    ok=False)

    def test_isolation_and_recalled_decision_drift(self):
        self.create(self.simple)
        scope = self.space + ":pack"
        decision = dict(id="rule", revision=1, owner="shop", subject="packing", value="Paper",
                        evidence="Sample", approval="Fixture", audience=["pack"],
                        scope="shared", status="approved")

        def approve():
            token = self.call("decide", self.space, data=decision)["preview"]
            self.call("decide", self.space, "--approve", token, "--broaden", data=decision)

        approve()
        brief = message("todo", pack=item("Private example", decisions=["rule"]))
        self.intake("capture", 0, data=brief, ok=False)
        self.intake("capture", 0, scope=scope, data=brief)
        self.assertEqual(self.intake("inspect", scope=scope)["ready"], ["pack"])
        self.assertEqual(self.intake("inspect")["items"], {})
        self.intake("inspect", scope=self.space + ":other", ok=False)
        decision.update(revision=2, status="revoked")
        approve()
        self.assertEqual(self.intake("reconcile", scope=scope)["items"]["pack"]["recheck"],
                         ["decision:rule"])
        self.intake("advance", 1, scope=scope, data=dict(op="claim", key="pack", evidence="Test"), ok=False)
        self.assertFalse(self.intake("inspect", scope=scope)["ready"])
        a, _ = self.repo("a")
        b, _ = self.repo("b")
        self.intake("capture", 0, scope="repo", cwd=a, data=message("one", a=item("Local")))
        self.assertFalse(self.intake("inspect", scope="repo", cwd=b)["items"])
        self.assertEqual(self.intake("inspect", scope="repo", cwd=a)["ready"], ["a"])

    def test_collisions_cycles_corruption_and_unsafe_paths(self):
        for msg in [message("oops", a=item("Bad", after=["missing"])),
                    message("loop", a=item("A", uses=["b"]), b=item("B", after=["a"])),
                    message("bad", a=item("Gibberish", "untrusted")),
                    message("../escape", a=item("Bad"))]:
            self.intake("capture", 0, data=msg, ok=False)
        self.intake("capture", 0, data=message("a", a=item("Draft")))
        self.intake("capture", 0, data=message("b", b=item("Other")), ok=False)
        self.intake("capture", 1, data=message("a", a=item("Altered")), ok=False)
        self.intake("capture", 1, data=message("b", a=item("Same key")), ok=False)
        self.advance(1, "a", "claim")
        base = self.home / ".rigger/intake/personal"
        last = base / "00000002.json"
        data = last.read_bytes()
        last.write_bytes(data.replace(b"claim", b"other"))
        self.intake("inspect", ok=False)
        last.write_bytes(data)
        first = base / "00000001.json"
        first.rename(base / "away")
        self.intake("inspect", ok=False)
        first.symlink_to(base / "away")
        self.intake("inspect", ok=False)

    def test_receipts_do_not_leak_unrelated_or_replaced_starts(self):
        draft = message("draft", work=item("First"))
        self.intake("capture-only", 0, data=draft)
        self.intake("adopt", 1, "draft", data={"evidence": "Confirmed"})
        self.assertFalse(self.intake("capture-only", 0, data=draft)["ready"])
        second = message("second", work=item("Second", change="replace"), more=item("Private extra"))
        self.intake("capture", 2, data=second)
        self.intake("capture-only", 3, data=message("wait", work=item("Private pending")))
        self.intake("receipt", "", ok=False)
        receipt = self.intake("receipt", "draft")
        self.assertNotIn("Private", json.dumps(receipt))
        self.assertFalse(receipt["ready"])
        self.assertFalse(self.intake("capture-only", 0, data=draft)["ready"])
        self.assertEqual(receipt["items"]["work"]["summary"], "Second")
        duplicate = json.dumps(message("third", new=item("One"))).replace(
            '"new":', '"new": {}, "new":')
        self.intake("capture", 4, data=duplicate, ok=False)

    def test_new_prerequisite_and_recovery_link_after_change(self):
        brief = message("start", flag=item("Blue", "remember"), proof=item("Verify", uses=["flag"]),
                        gate=item("Ask", "decide"))
        self.intake("capture", 0, data=brief)
        for extra in (dict(after=["gate"]), dict(uses=[]), dict(decisions=["missing"])):
            self.intake("capture", 1, data=message("retry", proof=item("Again", change="repeat", **extra)),
                        ok=False)
        self.advance(1, "proof", "claim")
        self.intake("capture", 2, data=message("edit", flag=item("Purple", "remember", change="replace")))
        self.advance(3, "proof", "done", ok=False)
        self.advance(3, "proof", "hold", next="Check child")
        self.advance(4, "proof", "link", run="actual-child")
        self.assertEqual(self.intake("reconcile")["items"]["proof"]["run"], "actual-child")
        self.advance(5, "proof", "resume", next="Continue", ok=False)
        self.assertEqual(self.intake("capture", 0, data=brief)["ready"], [])

    def test_competing_claims_and_interruption(self):
        import subprocess
        import sys
        self.intake("capture", 0, data=message("first", work=item("Prepare sample")))
        args = [sys.executable, "-I", "-B", self.pkg / "scripts/intake.py", "personal", "advance", "1"]
        event = json.dumps({"op": "claim", "key": "work", "evidence": "Permission checked"}).encode()

        def start():
            return subprocess.Popen(args, cwd=self.home, env=self.env, stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        with start() as interrupted:
            interrupted.stdin.write(event[:10])
            interrupted.kill()
            interrupted.communicate()
        self.assertEqual(self.intake("inspect")["ready"], ["work"])
        with start() as one, start() as two:
            for proc in [one, two]:
                proc.stdin.write(event)
                proc.stdin.close()
                proc.stdin = None
            results = [proc.communicate(timeout=30) for proc in [one, two]]
            self.assertEqual(sorted([one.returncode, two.returncode]), [0, 1], results)
        saved = self.intake("inspect")
        self.assertEqual(saved["index"], 2)
        self.assertFalse(saved["ready"])
        self.assertEqual(saved["items"]["work"]["status"], "running")

    def test_missing_latest_claim_cannot_reopen_work(self):
        self.intake("capture", 0, data=message("first", work=item("Prepare sample")))
        self.advance(1, "work", "claim")
        path = self.home / ".rigger/intake/personal/00000002.json"
        path.unlink()
        self.assertIn("missing claim checkpoint", self.intake("inspect", ok=False))
        self.advance(1, "work", "claim", ok=False)
        self.assertFalse(path.exists())
