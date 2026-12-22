"""Exercise the installed foreman through new processes and a disposable home."""
from copy import deepcopy
import json
from test_workspace import WorkspaceCase


def example():
    return dict(scope="offer", revision="A", plan={
        "decision": "Launch the monthly offer?",
        "needs": {"page": dict(capability="copy", why="Check terms", independent=True),
                  "bill": dict(capability="billing", why="Check checkout", independent=True)},
        "specialists": {"alex": {"copy": "Checked terms"}, "bea": {"billing": "Tested checkout"}}
    }, inputs={"page": {"offer": "New customers pay $29.99"},
               "bill": {"checkout": "Test signup shows $19"}})


def response(**extra):
    return dict(position="hold", recommendation="Hold for verification",
                evidence=["Monthly amounts differ"], uncertainty="Ad missing", **extra)


class CoordinationTest(WorkspaceCase):
    def coord(self, *args, **kwargs):
        return self.call(*args, script="coordination", **kwargs)

    def begin(self, brief=None):
        self.state = self.coord("start", data=brief or example())
        self.key = self.state["run"]

    def act(self, op, ok=True, **params):
        output = self.coord("advance", self.key, self.state["index"], data=dict(op=op, **params), ok=ok)
        if ok:
            self.state = output
        return output

    def send(self, job, worker):
        packet = self.act("reserve", job=job, access="Scoped", revision=self.state["revision"])["packets"][job]
        args = dict(job=job, worker=worker, ticket=packet["ticket"])
        self.act("assign", isolated=True, **args)
        return dict(args, revision=packet["revision"])

    def test_current_rule_reaches_only_authorized_jobs(self):
        self.simple["workflows"]["help"] = {"factory": "shop", "purpose": "Recovery"}
        self.create(self.simple)
        row = dict(id="promise", revision=1, owner="shop", subject="access",
                   value="Show the obstacle in each ad. Exclude recovery.",
                   scope="shared", audience=["pack"], status="approved",
                   evidence="private interview", rationale="private words", approval="fixture")
        token = self.call("decide", self.space, data=row)["preview"]
        self.call("decide", self.space, "--approve", token, "--broaden", data=row)
        brief = example()
        brief.update(workspace=dict(space=self.space, workflow="pack", layout=1),
                     criteria={"page": {"promise": 1}, "bill": {"promise": 1}})
        brief["plan"]["decision"] = "Write and check two ads"
        brief["plan"]["needs"]["bill"].update(capability="review", why="Review both ads")
        brief["plan"]["specialists"]["bea"] = {"review": "Reviewed campaigns"}
        brief["inputs"] = {"page": {"draft": "Write"}, "bill": {"draft": "Check"}}
        self.begin(brief)
        for name in ("page", "bill"):
            state = self.act("reserve", job=name, revision="A", access="Scoped")
            packet = state["packets"][name]
            self.assertIn(row["value"], packet["inputs"]["project-promise"])
            self.assertIn("promise@1", packet["inputs"]["project-promise"])
            self.assertNotIn("private", json.dumps(packet))
        self.assertNotIn(row["value"], json.dumps(self.coord("history", self.key)))
        brief["workspace"]["workflow"] = "help"
        self.coord("start", data=brief, ok=False)
        del brief["criteria"]
        self.begin(brief)
        self.assertNotIn(row["value"], json.dumps(self.act("reserve", job="page",
                                                         revision="A", access="Help")))

    def test_private_packets_interruptions_and_actual_returns(self):
        self.begin()
        self.assertEqual(self.state["ready"], ["bill", "page"])
        self.assertEqual(self.state["review"]["finding"], "insufficient-participation")
        reserved = self.act("reserve", job="page", revision="A", access="Read page")
        self.assertNotIn("checkout", json.dumps(reserved["packets"]["page"]))
        self.assertEqual(reserved, self.coord("inspect", self.key))
        self.assertEqual(reserved["ready"], ["bill"])
        self.act("reserve", job="page", revision="A", access="retry", ok=False)
        self.coord("advance", self.key, 0, data={"op": "pause", "reason": "late"}, ok=False)
        assignment = dict(job="page", worker="agent-1", ticket=1)
        self.act("assign", isolated=False, ok=False, **assignment)
        self.act("assign", isolated=True, **assignment)
        self.act("return", result=response(), revision="old", ok=False, **assignment)
        self.act("return", result=response(), revision="A", **assignment)
        self.act("return", result=response(), revision="A", ok=False, **assignment)
        slot = self.act("reserve", job="bill", revision="A", access="Test only")["index"]
        self.act("assign", job="bill", ticket=slot, worker="agent-1", isolated=True, ok=False)
        self.act("assign", job="bill", ticket=slot, worker="agent-2", isolated=True)
        self.act("return", job="bill", ticket=slot, worker="wrong", revision="A", result=response(), ok=False)
        self.act("decline", job="bill", ticket=slot, reason="Cannot access checkout")
        self.assertEqual(self.state["jobs"]["bill"]["status"], "declined")
        self.assertEqual(self.state["review"]["missing"], ["bill"])
        self.assertEqual(self.state["review"]["independent_workers"], ["agent-1"])

    def test_correction_preserves_only_unaffected_judgments(self):
        brief = example()
        brief["plan"]["needs"]["terms"] = dict(capability="eligibility", why="Verify transition",
                                              after=["page", "bill"])
        brief["plan"]["specialists"]["cam"] = {"eligibility": "Reviewed transitions"}
        brief["inputs"]["terms"] = {"plan": "Keep the legacy offer"}
        self.begin(brief)
        self.act("reserve", job="terms", revision="A", access="early", ok=False)
        self.act("return", **self.send("page", "worker-one"), result=response())
        old = self.send("bill", "worker-two")
        self.act("return", **old, result=response())
        self.assertEqual(self.state["ready"], ["terms"])
        self.act("return", **self.send("terms", "worker-three"), result=response())
        self.assertEqual(self.state["review"]["finding"], "agreement")
        self.act("decide", recommendation="Hold", basis="Mismatch", remaining="Retest", owner="No action")
        self.act("correct", revision="B", inputs={"bill": {"checkout": "Replacement signup link"}},
                 reason="Earlier link was obsolete")
        self.assertEqual(self.state["ready"], ["bill"])
        self.assertIsNone(self.state["disposition"])
        self.assertEqual(self.state["review"]["finding"], "insufficient-participation")
        self.assertEqual(self.state["jobs"]["page"]["revision"], "A")
        self.assertEqual(self.state["holds"], ["bill", "terms"])
        self.assertEqual({r["job"] for r in self.state["reviews"]}, {"bill", "terms"})
        self.act("return", **old, result=response(), ok=False)
        self.act("return", **self.send("bill", "worker-four"), result=response())
        self.assertEqual(self.state["ready"], ["terms"])
        self.assertEqual(self.coord("history", self.key)["brief"], brief)

    def test_consultation_dissent_and_one_focused_second_round(self):
        events = []
        def consult(ok=True):
            return self.coord("preview", data=dict(brief=example(), events=events), ok=ok)
        for kind in ["instructions", "perspective", "knowledge"]:
            events.append(dict(op="use", kind=kind, reference="approved", effect="Check period"))
        self.assertEqual(consult()["review"]["assessments"], {})
        for job in ["bill", "page"]:
            ticket = len(events) + 1
            args = dict(job=job, ticket=ticket, worker="reader-" + job)
            result = response(objections=["Hold lacks evidence"] if job == "page" else [])
            events.extend([dict(op="reserve", job=job, access="Read", revision="A"),
                           dict(op="assign", **args, isolated=True),
                           dict(op="return", **args, result=result, revision="A")])
        events.append(dict(op="decide", recommendation="Hold", basis="Test link",
                           remaining="Review dissent", owner="Choose audience"))
        state = consult()
        self.assertEqual(state["review"]["finding"], "unresolved-disagreement")
        self.assertEqual(state["authority"], "consultation only")
        self.assertEqual(len(state["usage"]), 3)
        reopen = dict(op="reopen", jobs=["page"], question="Is this a new subscriber?",
                      reason="The price depends on eligibility")
        events.append(reopen)
        self.assertEqual(consult()["ready"], ["page"])
        args = dict(job="page", worker="new-reader", ticket=len(events)+1)
        result = response(conditions={"audience": dict(value="new", verifier="Offer owner")})
        events.extend([dict(op="reserve", job="page", revision="A", access="Read"),
                       dict(op="assign", **args, isolated=True),
                       dict(op="return", **args, revision="A", result=result)])
        self.assertEqual(consult()["review"]["finding"], "conditional-agreement")
        events.append(reopen)
        consult(ok=False)
        self.assertFalse((self.home / ".rigger").exists())

    def test_unsupported_host_and_incomplete_evidence(self):
        self.begin()
        self.act("unavailable", job="page", reason="No isolated channel")
        self.assertEqual(self.state["ready"], ["bill"])
        self.assertEqual(self.state["review"]["missing"], ["bill", "page"])
        self.act("use", kind="perspective", reference="billing", effect="Checked the link")
        self.assertEqual(self.state["review"]["independent_workers"], [])
        prior = deepcopy(self.state)
        for op in ("publish", "accept", "approve", "install"):
            self.act(op, job="bill", ok=False)
        self.assertEqual(prior, self.coord("inspect", self.key))

    def test_focus_stays_private_and_declined_recipient_cannot_switch_sides(self):
        brief = example()
        brief["plan"]["needs"]["bill"]["after"] = ["page"]
        self.begin(brief)
        self.act("return", **self.send("page", "first"), result=response())
        self.act("reopen", jobs=["page"], question="Private question", reason="Check disclosure")
        self.act("return", **self.send("page", "second"), result=response())
        packet = self.act("reserve", job="bill", revision="A", access="read")["packets"]["bill"]
        self.assertNotIn("Private question", json.dumps(packet))
        self.assertIsNone(packet["question"])

        self.begin()
        assigned = self.send("page", "declined-worker")
        self.act("decline", job="page", ticket=assigned["ticket"], reason="Conflict")
        self.act("replan", specialists=brief["plan"]["specialists"], reason="Retry")
        ticket = self.act("reserve", job="bill", revision="A", access="read")["index"]
        self.act("assign", job="bill", ticket=ticket, worker="declined-worker", isolated=True, ok=False)

    def test_overlapping_followups_preserve_each_jobs_own_question_and_limit(self):
        brief = example()
        brief["plan"]["needs"]["bill"]["after"] = ["page"]
        self.begin(brief)
        for job in ("page", "bill"):
            self.act("return", **self.send(job, job), result=response())
        for job in ("bill", "page"):
            self.act("reopen", jobs=[job], question="Verify " + job, reason="Conflicting facts")
        self.act("return", **self.send("page", "fresh-page"), result=response())
        self.assertEqual(self.state["jobs"]["bill"]["question"], "Verify bill")
        self.act("return", **self.send("bill", "fresh-bill"), result=response())
        self.act("reopen", jobs=["bill"], question="Again?", reason="Repeat", ok=False)

    def test_reopening_advisory_dissent_does_not_manufacture_agreement(self):
        brief = example()
        brief["plan"]["needs"]["ad"] = dict(capability="ads", why="Check ad", advisory=True)
        brief["plan"]["specialists"]["cam"] = {"ads": "Reviewed ad offers"}
        brief["inputs"]["ad"] = {"draft": "Old price"}
        self.begin(brief)
        for job in ("page", "bill"):
            self.act("return", **self.send(job, job), result=response())
        self.act("return", **self.send("ad", "third"), result=response(objections=["Wrong price"]))
        self.assertEqual(self.state["review"]["finding"], "unresolved-disagreement")
        self.act("reopen", jobs=["ad"], question="Which plan?", reason="Legacy price")
        self.act("unavailable", job="ad", reason="Reviewer busy")
        self.assertEqual(self.state["review"]["finding"], "insufficient-participation")
        self.assertEqual(self.state["review"]["objections"], {"ad": ["Wrong price"]})

    def test_required_work_and_its_prerequisites_get_limited_slots_first(self):
        brief = example()
        brief["capacity"] = dict(attempts=1, parallel=1)
        brief["plan"]["needs"]["bill"]["advisory"] = True
        self.begin(brief)
        self.assertEqual(self.state["ready"], ["page"])
        self.act("reserve", job="bill", revision="A", access="read", ok=False)
        brief["plan"]["needs"]["page"]["after"] = ["bill"]
        self.begin(brief)
        self.assertEqual(self.state["ready"], ["bill"])
