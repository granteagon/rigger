"""Exercise persisted consultation controls through fresh, isolated CLI processes."""
import time

from test_participation import need
from test_workspace import WorkspaceCase


class CoordinationControlsTest(WorkspaceCase):
    people = {"alex": {"billing": "Checkout audits"}, "bea": {"offer": "Offer reviews"}}
    needs = {"checkout": need("billing"), "page": need("offer")}

    def coordinate(self, *args, **kwargs):
        return self.call(*args, script="coordination", **kwargs)

    def begin(self, needs=None, controls=None, **options):
        plan = dict(decision="Launch the offer?", needs=needs or self.needs,
                    specialists=self.people, **(controls or {}))
        inputs = {name: {"draft": name + " excerpt"} for name in plan["needs"]}
        brief = dict(plan=plan, scope="Shop advice", revision="a", inputs=inputs, **options)
        return self.coordinate("start", data=brief)

    def advance(self, state, op, ok=True, **event):
        return self.coordinate("advance", state["run"], state["index"], ok=ok,
                               data=dict(op=op, **event))

    def reserve(self, state, job, ok=True):
        return self.advance(state, "reserve", job=job, revision="a", access="Read excerpt", ok=ok)

    def complete(self, reserved, job, isolated=False):
        receipt = dict(job=job, ticket=reserved["packets"][job]["ticket"], worker="worker-" + job)
        assigned = self.advance(reserved, "assign", **receipt, isolated=isolated)
        result = dict(position="hold", recommendation="Check price", evidence=["Checkout mismatch"],
                      uncertainty="New subscriber terms unknown")
        return self.advance(assigned, "return", **receipt, revision="a", result=result)

    def snapshot(self):
        base = self.home / ".rigger" / "coordination"
        return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in base.rglob("*") if p.is_file()}

    def test_pause_hides_packets_and_requires_scoped_resume(self):
        reserved = self.reserve(self.begin(), "checkout")
        paused = self.advance(reserved, "pause", reason="Check access")
        self.assertEqual(paused["ready"], [])
        self.assertEqual(paused["packets"], {})
        self.reserve(paused, "page", ok=False)
        self.advance(paused, "assign", job="checkout", ticket=reserved["packets"]["checkout"]["ticket"],
                     worker="reviewer", isolated=True, ok=False)
        resume = dict(scope="Shop advice", revision="a", rechecked="Access and slots verified")
        for change in (dict(scope="Other shop"), dict(revision="b"), dict(rechecked=" ")):
            self.advance(paused, "resume", ok=False, **dict(resume, **change))
        self.assertEqual(self.coordinate("inspect", paused["run"]), paused)
        active = self.advance(paused, "resume", **resume)
        self.assertEqual(active["packets"], reserved["packets"])
        self.assertEqual(active["ready"], ["page"])
        self.assertEqual(active["attempts"], 1)

    def test_agenda_is_selected_read_only_and_wake_uses_host_clock(self):
        now = int(time.time())
        due = self.advance(self.begin(), "defer", job="checkout", until=now - 60, reason="Wait")
        later = self.advance(self.begin(), "defer", job="page", until=now + 86400, reason="Wait")
        self.advance(self.begin(), "defer", job="page", until=now - 120, reason="Unselected")
        before = self.snapshot()
        self.assertEqual(self.coordinate("agenda", later["run"], due["run"]), [
            dict(run=due["run"], index=due["index"], job="checkout", until=now - 60, due=True),
            dict(run=later["run"], index=later["index"], job="page", until=now + 86400, due=False)])
        self.coordinate("agenda", due["run"], due["run"], ok=False)
        self.advance(later, "wake", job="page", ok=False)
        self.advance(later, "wake", job="page", observed=now + 86400, ok=False)
        self.reserve(due, "checkout", ok=False)
        self.assertEqual(self.coordinate("inspect", due["run"]), due)
        self.assertEqual(self.snapshot(), before)
        awake = self.advance(due, "wake", job="checkout")
        self.assertEqual(awake["ready"], ["checkout", "page"])
        self.assertEqual(awake["attempts"], 0)
        self.assertEqual(self.coordinate("agenda", due["run"]), [])
        event = self.coordinate("history", due["run"])["events"][-1]
        self.assertLessEqual(now, event["observed"])
        self.assertLessEqual(event["observed"], int(time.time()))

    def test_pause_and_temporary_unavailability_preserve_deferred_work(self):
        due = self.advance(self.begin(), "defer", job="page", until=1, reason="Wait for quote")
        paused = self.advance(due, "pause", reason="Review budget")
        self.assertFalse(self.coordinate("agenda", due["run"])[0]["due"])
        self.advance(paused, "wake", job="page", ok=False)
        active = self.advance(paused, "resume", scope="Shop advice", revision="a",
                              rechecked="Scope and budget confirmed")
        away = self.advance(active, "replan", specialists={}, reason="Away")
        back = self.advance(away, "replan", specialists=self.people, reason="Returned")
        self.assertEqual(back["ready"], ["checkout"])
        self.assertEqual(back["jobs"]["page"]["until"], 1)
        self.assertTrue(self.coordinate("agenda", back["run"])[0]["due"])
        self.assertIn("page", self.advance(back, "wake", job="page")["ready"])

    def test_parallel_limit_releases_but_attempts_do_not_refill(self):
        needs = dict(self.needs, terms=need("offer"))
        start = self.begin(needs, capacity=dict(parallel=1, attempts=2))
        self.assertEqual(start["ready"], ["checkout"])
        reserved = self.reserve(start, "checkout")
        self.assertEqual(reserved["ready"], [])
        self.reserve(reserved, "page", ok=False)
        self.advance(reserved, "replan", specialists=self.people, reason="Refresh", ok=False)
        done = self.complete(reserved, "checkout")
        self.assertEqual(done["ready"], ["page"])
        second = self.reserve(done, "page")
        failed = self.advance(second, "unavailable", job="page", reason="No channel",
                              ticket=second["packets"]["page"]["ticket"])
        retry = self.advance(failed, "replan", specialists=self.people, reason="Channel restored")
        self.assertEqual(retry["attempts"], 2)
        self.assertEqual(retry["ready"], [])
        self.assertEqual(retry["holds"], ["page", "terms"])
        for job in retry["holds"]:
            self.reserve(retry, job, ok=False)

    def test_same_specialist_cannot_take_two_jobs_at_once(self):
        state = self.begin(dict(self.needs, terms=need("offer")), capacity=dict(parallel=3))
        self.assertEqual(state["ready"], ["checkout", "page"])
        page = self.reserve(state, "page")
        self.assertEqual(page["ready"], ["checkout"])
        self.reserve(page, "terms", ok=False)
        done = self.complete(page, "page")
        self.assertEqual(done["ready"], ["checkout", "terms"])

    def test_assessment_changes_open_selection_without_erasing_the_return(self):
        state = self.begin(dict(page=need("offer"), terms=need("offer", after=["page"])))
        reserved = self.reserve(state, "page")
        assessment = dict(job="page", ticket=reserved["packets"]["page"]["ticket"],
                          suitable=False, evidence="Missed the subscriber exception")
        self.advance(reserved, "assess", ok=False, **assessment)
        done = self.complete(reserved, "page")
        self.assertEqual(done["ready"], ["terms"])
        self.advance(done, "assess", ok=False, **dict(assessment, evidence=""))
        assessed = self.advance(done, "assess", **assessment)
        self.assertEqual(assessed["ready"], [])
        self.reserve(assessed, "terms", ok=False)
        roster = dict(self.people, cam={"offer": "Subscription terms specialist"})
        fresh = self.advance(assessed, "replan", specialists=roster, reason="Backup available")
        self.assertEqual(fresh["jobs"]["page"], done["jobs"]["page"])
        self.assertEqual(fresh["jobs"]["terms"]["specialist"], "cam")
        self.assertEqual(fresh["ready"], ["terms"])
        self.assertEqual(fresh["qualifications"][0]["specialist"], "bea")
        self.assertIn("terms", self.reserve(fresh, "terms")["packets"])

    def test_closed_work_satisfies_dependencies_without_qualifying_new_work(self):
        needs = dict(page=need("offer"), terms=need("offer", after=["page"]),
                     audit=need("billing", independent=True, after=["page"]))
        done = self.complete(self.reserve(self.begin(needs), "page"), "page")
        roster = {"cam": {"offer": "Terms reviews"}, "bea": {"billing": "Billing checks"}}
        fresh = self.advance(done, "replan", specialists=roster, reason="Bea only covers billing now")
        self.assertEqual(fresh["jobs"]["terms"]["specialist"], "cam")
        self.assertEqual(fresh["jobs"]["terms"]["after"], ["page"])
        self.assertEqual(fresh["jobs"]["audit"]["status"], "blocked")
        self.assertEqual(fresh["ready"], ["terms"])
        self.assertEqual(fresh["jobs"]["page"], done["jobs"]["page"])
        absent = self.advance(fresh, "replan", specialists={"cam": roster["cam"]}, reason="Bea left")
        self.assertEqual(absent["ready"], ["terms"])
        self.assertEqual(absent["jobs"]["terms"]["specialist"], "cam")

    def test_replanning_preserves_exclusions_named_roles_and_closed_independence(self):
        needs = dict(checkout=need("billing", independent=True, advisory=True), page=need("offer"),
                     terms=need("offer", specialist="bea"))
        state = self.begin(needs, controls=dict(exclude=["cam"], only=["alex", "bea", "cam", "dean"]))
        closed = self.complete(self.reserve(state, "checkout"), "checkout", isolated=True)
        roster = {person: {"offer": "Offer reviews"} for person in ("alex", "cam", "erin")}
        blocked = self.advance(closed, "replan", specialists=roster, reason="Bea unavailable")
        self.assertEqual(blocked["ready"], [])
        self.assertEqual(blocked["holds"], ["page", "terms"])
        self.assertEqual(blocked["jobs"]["checkout"], closed["jobs"]["checkout"])
        backup = self.advance(blocked, "replan", specialists=dict(roster, dean={"offer": "Qualified"}),
                              reason="New reviewer available")
        self.assertEqual(backup["ready"], ["page"])
        self.assertEqual(backup["jobs"]["page"]["specialist"], "dean")
        self.assertEqual(backup["jobs"]["terms"]["requested"], "bea")
        self.assertEqual(backup["jobs"]["terms"]["status"], "blocked")
        self.assertEqual(backup["review"]["assessments"], closed["review"]["assessments"])

    def assert_scope_denied(self, state, message):
        before = self.snapshot()
        for op in ("inspect", "history", "agenda"):
            self.assertIn(message, self.coordinate(op, state["run"], ok=False))
        self.assertIn(message, self.reserve(state, "checkout", ok=False))
        self.assertEqual(self.snapshot(), before)

    def test_workspace_reassignment_denies_read_and_dispatch(self):
        space = self.create(self.simple)
        state = self.begin(workspace=dict(space=space, workflow="pack", layout=1))
        self.simple["factories"]["shop"]["owner"] = "New owner"
        self.call("revise", space, 1, data=self.simple)
        self.assert_scope_denied(state, "workspace changed")

    def test_only_changes_to_applicable_knowledge_deny_read_and_dispatch(self):
        self.simple["workflows"]["stock"] = dict(factory="shop", purpose="Count stock")
        space = self.create(self.simple)

        def approve(revision, value):
            row = dict(id="price", revision=revision, owner="shop", subject="amount", value=value,
                       audience=["pack"], scope="shared", status="approved",
                       evidence="Price list", approval="Fixture receipt")
            preview = self.call("decide", space, data=row)
            self.call("decide", space, "--approve", preview["preview"], "--broaden", data=row)

        approve(1, "$19")
        pack = self.begin(workspace=dict(space=space, workflow="pack", layout=1))
        stock = self.begin(workspace=dict(space=space, workflow="stock", layout=1))
        self.advance(stock, "use", kind="knowledge", reference="price", effect="Check totals", ok=False)
        used = self.advance(pack, "use", kind="knowledge", reference="price", effect="Check totals")
        approve(2, "$29")
        self.assert_scope_denied(used, "approved decisions changed")
        self.assertEqual(self.coordinate("inspect", stock["run"]), stock)
        self.assertIn("checkout", self.reserve(stock, "checkout")["packets"])
