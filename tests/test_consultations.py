"""Exercise shortcut limits through the installed, transient coordination path."""
from copy import deepcopy

from test_coordination import example, response
from test_workspace import WorkspaceCase


class ConsultationTest(WorkspaceCase):
    def preview(self, brief, kind=None, events=None, ok=True, **scope):
        args = ["preview"]
        if kind:
            args.extend(["--consult", kind])
        return self.call(*args, script="coordination", ok=ok,
                         data=dict(scope, brief=brief, events=events or []))

    def test_consensus_matches_ordinary_and_named_independent_reviews(self):
        brief = example()
        events = []
        for job, worker in (("page", "reviewer-a"), ("bill", "reviewer-b")):
            receipt = dict(job=job, worker=worker, ticket=len(events) + 1)
            events.extend([dict(op="reserve", job=job, revision="A", access="Own input"),
                           dict(op="assign", isolated=True, **receipt),
                           dict(op="return", revision="A", result=response(), **receipt)])
        ordinary = self.preview(brief, events=events)
        self.assertEqual(ordinary["review"]["finding"], "agreement")
        for job, specialist in (("page", "alex"), ("bill", "bea")):
            brief["plan"]["needs"][job]["specialist"] = specialist
        named = self.preview(brief, events=events)
        for job in brief["plan"]["needs"].values():
            del job["independent"]
            del job["specialist"]
        events[1]["specialist"] = "alex"
        events[4]["specialist"] = "bea"
        actual = self.preview(brief, "consensus", events)
        self.assertEqual(actual["review"], named["review"])
        self.assertEqual(actual, ordinary)
        events[-1]["result"]["position"] = "launch"
        events[-1]["result"]["recommendation"] = "Launch"
        self.assertEqual(self.preview(brief, "consensus", events)["review"]["finding"],
                         "unresolved-disagreement")
        events[1]["isolated"] = False
        self.preview(brief, "consensus", events[:2], ok=False)
        self.assertFalse((self.home / ".rigger").exists())

    def test_consensus_does_not_count_one_person_twice_or_override_solo(self):
        brief = example()
        plan = brief["plan"]
        plan["specialists"]["alex"].update(plan["specialists"].pop("bea"))
        for job in plan["needs"].values():
            job["independent"] = False
        self.assertEqual(self.preview(brief)["holds"], ["bill", "page"])
        self.assertEqual(sum(j["status"] == "planned" for j in self.preview(brief)["jobs"].values()), 2)
        result = self.preview(brief, "consensus")
        self.assertEqual(sum(j["status"] == "blocked" for j in result["jobs"].values()), 1)
        self.assertEqual(result["review"]["finding"], "insufficient-participation")
        plan["solo"] = True
        self.assertFalse(self.preview(brief, "consensus")["ready"])
        plan["needs"]["bill"]["independent"] = "false"
        self.preview(brief, "consensus", ok=False)

    def test_two_workers_for_one_specialist_cannot_establish_agreement(self):
        for kind, key in (("board", "business"), ("leadership", "leads")):
            for second in ("alex", "bea"):
                with self.subTest(kind=kind, second=second):
                    brief = example()
                    plan = brief["plan"]
                    plan["specialists"]["alex"].update(plan["specialists"]["bea"])
                    events = []
                    for job, person in (("bill", second), ("page", "alex")):
                        plan["needs"][job].update(independent=False, specialist=person)
                        receipt = dict(job=job, worker="worker-" + job, ticket=len(events) + 1)
                        events.extend([dict(op="reserve", job=job, revision="A", access="Own input"),
                                       dict(op="assign", specialist=person, isolated=True, **receipt),
                                       dict(op="return", revision="A", result=response(), **receipt)])
                    audience = ["alex"] if second == "alex" else ["alex", "bea"]
                    result = self.preview(brief, kind, events, **{key: audience})["review"]
                    self.assertEqual(len(result["assessments"]), 2)
                    expected = "insufficient-participation" if second == "alex" else "agreement"
                    self.assertEqual(result["finding"], expected)

    def test_business_and_lead_scopes_narrow_the_same_plan(self):
        for kind, alias, key in (("board", "board-decision", "business"),
                                 ("leadership", "ask-leadership", "leads")):
            with self.subTest(kind=kind):
                brief = example()
                scope = {key: ["bea"]}
                result = self.preview(brief, kind, **scope)
                self.assertEqual(result["ready"], ["bill"])
                self.assertEqual(result, self.preview(brief, alias, **scope))
                self.assertFalse(self.preview(brief, kind, **{key: []})["ready"])
                self.preview(brief, kind, ok=False)
                self.preview(brief, kind, ok=False, **{key: "bea"})
                self.preview(brief, kind, ok=False, **{key: ["bea", "bea"]})
                brief["plan"]["only"] = ["alex"]
                self.assertFalse(self.preview(brief, kind, **scope)["ready"])
                brief["plan"]["only"] = ["alex", "bea"]
                brief["plan"]["exclude"] = ["bea"]
                self.assertFalse(self.preview(brief, kind, **scope)["ready"])

    def test_leadership_sequence_and_named_gap_survive_replanning(self):
        brief = example()
        brief["plan"]["needs"]["bill"]["after"] = ["page"]
        brief["plan"]["needs"]["page"]["specialist"] = "alex"
        self.assertEqual(self.preview(brief, "leadership", leads=["alex", "bea"])["ready"], ["page"])
        roster = brief["plan"]["specialists"]
        events = [dict(op="replan", reason="Availability change", specialists=roster)]
        result = self.preview(brief, "leadership", events, leads=["bea"])
        self.assertEqual(result["ready"], [])
        self.assertEqual(result["jobs"]["page"]["requested"], "alex")
        self.assertIn("waiting", result["jobs"]["bill"]["reason"])

    def test_assignment_cannot_move_to_a_different_specialist_on_replay(self):
        brief = example()
        brief["plan"]["specialists"]["cora"] = {"copy": "Reviewed copy"}
        events = [dict(op="reserve", job="page", revision="A", access="Terms"),
                  dict(op="assign", job="page", ticket=1, worker="worker-a", isolated=True),
                  dict(op="return", job="page", ticket=1, worker="worker-a",
                       revision="A", result=response())]
        self.preview(brief, "board", events, business=["alex", "bea"], ok=False)
        events[1]["specialist"] = "alex"
        state = self.preview(brief, "board", events, business=["alex", "bea"])
        self.assertEqual(state["assignments"][0]["specialist"], "alex")
        self.preview(brief, "board", events, business=["cora", "bea"], ok=False)
        self.preview(brief, "leadership", events, leads=["cora", "bea"], ok=False)
        changed = deepcopy(brief)
        changed["plan"]["only"] = ["cora", "bea"]
        self.preview(changed, "consensus", events, ok=False)

    def test_repeated_selector_cannot_discard_an_earlier_limit(self):
        for first, second, scope in (("board", "consensus", {}),
                                     ("consensus", "board", {"business": ["alex"]}),
                                     ("board", "leadership", {"leads": ["alex"]})):
            self.call("preview", "--consult", first, "--consult", second, script="coordination",
                      data=dict(scope, brief=example(), events=[]), ok=False)

    def test_no_cross_routing_or_recorded_start(self):
        for kind, wrong in (("board", "leads"), ("leadership", "business"),
                            ("consensus", "business"), (None, "leads")):
            self.preview(example(), kind, ok=False, **{wrong: ["alex"]})
        for name in ("setup", "boardroom", "release", "board #123"):
            self.preview(example(), name, ok=False)
        self.call("start", "--consult", "board", script="coordination", data=example(), ok=False)
        self.assertFalse((self.home / ".rigger").exists())
