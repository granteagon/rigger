"""Exercise review preferences with the installed helper and a controlled host clock."""
from concurrent.futures import ThreadPoolExecutor
import json

from test_intake import item, message
from test_workspace import WorkspaceCase


class ReviewCycleTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        # Change only the test host's clock. Production CLI accepts no date or lease override.
        (self.pkg / "scripts/clock.py").write_text("""
from datetime import datetime
import os
import runpy
import time
time.time = lambda: datetime.fromisoformat(os.environ["NOW"]).timestamp()
runpy.run_path(os.path.join(os.path.dirname(__file__), "review_cycle.py"), run_name="__main__")
""")

    def cycle(self, *args, day=None, scope="personal", **kw):
        if day:
            return self.call(scope, *args, script="clock", env=dict(self.env, NOW=day), **kw)
        return self.call(scope, *args, script="review_cycle", **kw)

    def capture(self, index, name):
        self.call("personal", "capture", index, script="intake",
                  data=message(name, **{name: item("Confidential trial " + name)}))

    def test_preview_and_skipping_leave_no_trace(self):
        for cadence, due in (("weekly", "2027-01-04"), ("monthly", "2027-01-01"),
                             ("quarterly", "2027-01-01")):
            result = self.cycle("preview", cadence, day="2026-12-31")
            self.assertEqual((result["status"], result["due"]), ("preview", due))
        self.cycle("enable", "daily", ok=False)
        self.cycle("resume", ok=False)
        self.cycle("pause", ok=False)
        self.cycle("finish", "anything", ok=False)
        for action in ("status", "claim", "off"):
            self.assertEqual(self.cycle(action), {"status": "off"})
        self.assertFalse((self.home / ".rigger").exists())

    def test_month_end_and_quiet_catch_up(self):
        result = self.cycle("enable", "monthly", day="2028-01-31")
        self.assertEqual(result["due"], "2028-02-01")
        self.assertEqual(self.cycle("status", day="2028-01-31"), result)
        self.assertEqual(self.cycle("claim", day="2028-01-31"), result)
        lease = self.cycle("claim", day="2028-02-29")
        self.assertEqual(lease["index"], 0)
        settled = self.cycle("finish", lease["token"], day="2028-02-29")
        self.assertEqual(settled["last_review"], "2028-02-29")
        self.assertEqual(settled["due"], "2028-03-01")
        self.assertEqual(self.cycle("claim", day="2028-02-29"), settled)
        late = self.cycle("claim", day="2028-08-06")
        self.assertEqual(self.cycle("finish", late["token"], day="2028-08-06")["due"], "2028-09-01")

    def test_finish_rejects_changed_history_and_recovers(self):
        self.capture(0, "first")
        self.assertEqual(self.cycle("enable", "weekly", day="2026-12-28")["since"], 1)
        self.capture(1, "second")
        lease = self.cycle("claim", day="2027-01-04")
        self.assertEqual((lease["since"], lease["index"]), (1, 2))
        self.assertNotIn("Confidential", json.dumps(lease))
        self.capture(2, "third")
        self.cycle("finish", "other", day="2027-01-04", ok=False)
        self.cycle("finish", lease["token"], day="2027-01-04", ok=False)
        retry = self.cycle("claim", day="2027-01-04")
        self.assertEqual((retry["since"], retry["index"]), (1, 3))
        settled = self.cycle("finish", retry["token"], day="2027-01-04")
        self.assertEqual(settled["since"], 3)
        self.cycle("finish", retry["token"], day="2027-01-04", ok=False)
        next_lease = self.cycle("claim", day="2027-01-11")
        (self.home / ".rigger/intake/personal/00000003.json").unlink()
        self.cycle("finish", next_lease["token"], day="2027-01-11", ok=False)
        self.cycle("claim", day="2027-01-11", ok=False)

    def test_revocation_invalidates_lease(self):
        scope = self.create(self.simple) + ":pack"
        decision = dict(id="rule", revision=1, owner="shop", subject="packing", value="Paper",
                        evidence="Sample", approval="Fixture", audience=["pack"],
                        scope="shared", status="approved")

        def approve():
            token = self.call("decide", self.space, data=decision)["preview"]
            self.call("decide", self.space, "--approve", token, "--broaden", data=decision)

        approve()
        self.call(scope, "capture", 0, script="intake",
                  data=message("jobs", box=item("Private instruction", decisions=["rule"])))
        self.cycle("enable", "weekly", scope=scope, day="2020-02-01")
        lease = self.cycle("claim", scope=scope)
        decision.update(revision=2, status="revoked")
        approve()
        review = self.call(scope, "--since", lease["since"], script="check_in")
        self.assertEqual(review["items"]["box"]["status"], "recheck")
        self.assertNotIn("Private instruction", json.dumps(review))
        self.assertEqual(review["changed"], [])  # No new intake. The decision changed separately.
        self.cycle("finish", lease["token"], ok=False, scope=scope)
        self.assertEqual(self.cycle("claim", scope=scope)["status"], "claimed")

    def test_change_cadence_keeps_baseline_and_pause(self):
        initial = self.cycle("enable", "weekly", day="2026-02-05")
        self.capture(0, "new")
        self.assertEqual(self.cycle("enable", "weekly", day="2026-02-10"), initial)
        self.cycle("pause")
        self.cycle("enable", "monthly", ok=False)
        self.assertEqual(self.cycle("status")["status"], "paused")
        self.cycle("resume")
        proposal = self.cycle("preview", "monthly", day="2026-02-10")
        self.assertEqual(self.cycle("status"), initial)
        self.assertEqual(proposal["since"], 0)
        self.assertEqual(proposal["due"], "2026-03-01")
        self.assertEqual(self.cycle("enable", "monthly", day="2026-02-10"),
                         dict(proposal, status="active"))

    def test_race_expiry_and_retry(self):
        self.cycle("enable", "quarterly", day="2026-03-31")
        with ThreadPoolExecutor(4) as pool:
            replies = list(pool.map(lambda _: self.cycle("claim", day="2026-04-01"), range(4)))
        self.assertEqual(sorted(r["status"] for r in replies), ["busy"] * 3 + ["claimed"])
        token, = [r["token"] for r in replies if "token" in r]
        self.cycle("finish", token, day="2026-04-01T00:15", ok=False)
        retry = self.cycle("claim", day="2026-04-01T00:16")
        self.assertNotEqual(retry["token"], token)
        self.cycle("finish", token, day="2026-04-01T00:16", ok=False)
        self.assertEqual(self.cycle("finish", retry["token"], day="2026-04-01T00:17")["due"],
                         "2026-07-01")

    def test_pause_resume_stop_and_scope(self):
        self.cycle("enable", "weekly", day="2020-01-01")
        lease = self.cycle("claim")
        self.assertEqual(self.cycle("pause")["status"], "paused")
        self.cycle("finish", lease["token"], ok=False)
        self.assertEqual(self.cycle("claim")["status"], "paused")
        self.cycle("resume")
        retry = self.cycle("claim")
        self.assertNotEqual(retry["token"], lease["token"])
        self.assertEqual(self.cycle("off"), {"status": "off"})
        self.cycle("finish", retry["token"], ok=False)
        self.assertEqual(self.cycle("status"), {"status": "off"})
        first, _ = self.repo("one")
        second, _ = self.repo("two")
        self.cycle("enable", "weekly", scope="repo", cwd=first)
        self.assertEqual(self.cycle("status", scope="repo", cwd=second)["status"], "off")
        self.assertEqual(self.cycle("status", scope="repo", cwd=first)["cadence"], "weekly")
        self.simple["workflows"]["ship"] = dict(factory="shop", purpose="Send orders")
        space = self.create(self.simple)
        self.cycle("enable", "monthly", scope=space + ":pack")
        self.assertEqual(self.cycle("status", scope=space + ":ship")["status"], "off")
        self.cycle("status", scope=space + ":unknown", ok=False)

    def test_private_state_rejects_damage_and_links(self):
        self.cycle("enable", "weekly")
        config = self.home / ".rigger/intake/personal/review-cycle"
        self.assertEqual(config.stat().st_mode & 0o077, 0)
        stamp = config.stat().st_mtime_ns
        self.cycle("status")
        self.assertEqual(config.stat().st_mtime_ns, stamp)
        config.chmod(0o644)
        self.cycle("claim", ok=False)
        config.chmod(0o600)
        config.write_text("{}")
        self.cycle("enable", "weekly", ok=False)
        config.unlink()
        target = self.home / "unrelated"
        target.write_text("keep")
        config.symlink_to(target)
        self.cycle("status", ok=False)
        self.cycle("enable", "weekly", ok=False)
        self.assertEqual(target.read_text(), "keep")

    def test_return_to_project_then_ask_again(self):
        self.capture(0, "previous")
        self.cycle("enable", "weekly", day="2026-02-05")
        self.capture(1, "today")
        claim = self.cycle("claim", day="2026-02-09")
        report = self.call("personal", "--since", claim["since"], script="check_in")
        self.assertEqual(report["changed"], ["today"])
        self.assertEqual(self.cycle("status", day="2026-02-09")["status"], "busy")
        self.cycle("finish", claim["token"], day="2026-02-09")
        self.assertEqual(self.cycle("claim", day="2026-02-09")["status"], "active")
        self.assertEqual(self.call("personal", script="check_in")["items"], report["items"])
        self.cycle("off")
        self.assertEqual(self.call("personal", script="check_in")["items"], report["items"])
