"""First-pass selection through a disposable, isolated Core installation."""
from test_workspace import WorkspaceCase


def need(capability, **controls):
    return dict(capability=capability, why="Verify " + capability, **controls)


class ParticipationTest(WorkspaceCase):
    people = {"alex": {"offer": "Offer checks", "billing": "Verified checkout work"},
              "bea": {"offer": "Ad copy review"}, "cam": {"decision": "Launch lead"}}

    def plan(self, needs, people=None, **controls):
        brief = dict(decision="Should we launch?", needs=needs,
                     specialists=self.people if people is None else people, **controls)
        return self.call(script="participation", data=brief)

    def test_independent_review_before_recommendation(self):
        jobs = {"copy": need("offer", independent=True),
                "checkout": need("billing", independent=True),
                "recommend": need("decision", after=["checkout", "copy"])}
        plan = self.plan(jobs)
        self.assertEqual(plan["waves"], [["checkout", "copy"], ["recommend"]])
        self.assertEqual(plan["ready"], ["checkout", "copy"])
        self.assertEqual(plan["holds"], [])
        self.assertEqual(plan["jobs"]["copy"]["specialist"], "bea")
        self.assertEqual(plan["jobs"]["checkout"]["evidence"], "Verified checkout work")
        self.assertEqual(plan["jobs"]["recommend"]["after"], ["checkout", "copy"])
        self.assertEqual(plan["jobs"]["copy"]["why"], "Verify offer")
        self.assertEqual(plan, self.plan(dict(reversed(list(jobs.items()))),
                                         dict(reversed(list(self.people.items())))))
        self.assertFalse((self.home / ".rigger").exists())

    def test_installed_guide_example(self):
        entry = (self.pkg / "SKILL.md").read_text()
        self.assertIn("(references/participation.md)", entry)
        guide = (self.pkg / "references/participation.md").read_text()
        packet = guide.split("```json\n", 1)[1].split("```", 1)[0]
        plan = self.call(script="participation", data=packet)
        self.assertEqual(plan["waves"], [["checkout", "page"], ["terms"]])
        self.assertEqual(plan["holds"], [])
        self.assertFalse((self.home / ".rigger").exists())

    def test_scarce_reviewer_and_advisory_prerequisite(self):
        jobs = {"initial": need("offer", independent=True, advisory=True),
                "check": need("billing", after=["initial"]),
                "extra": need("decision")}
        # Alex alone can check billing. Reserving Alex for the first opinion
        # would prevent the required check.
        plan = self.plan(jobs)
        self.assertEqual(plan["jobs"]["initial"]["specialist"], "bea")
        self.assertEqual(plan["waves"], [["extra", "initial"], ["check"]])
        blocked = self.plan(jobs, exclude=["alex", "bea"])
        self.assertEqual(blocked["holds"], ["check"])
        self.assertEqual(blocked["ready"], ["extra"])

    def test_smallest_qualified_team_without_double_booking(self):
        people = {"a": {"offer": "Offer only"}, "b": {"billing": "Checkout only"},
                  "pair": self.people["alex"]}
        jobs = {"copy": need("offer"), "checkout": need("billing")}
        plan = self.plan(jobs, people)
        self.assertEqual({j["specialist"] for j in plan["jobs"].values()}, {"pair"})
        self.assertEqual(plan["waves"], [["checkout"], ["copy"]])
        self.assertEqual(plan["ready"], ["checkout"])
        self.assertEqual(self.plan({})["waves"], [])

    def test_limits_and_missing_capabilities_hold_only_dependent_work(self):
        jobs = {"copy": need("offer"), "checkout": need("billing", specialist="alex"),
                "recommend": need("decision", after=["checkout"]),
                "optional": need("translation", advisory=True)}
        for controls in ({"only": ["bea", "cam"]}, {"exclude": ["alex"]}):
            plan = self.plan(jobs, **controls)
            self.assertEqual(plan["waves"], [["copy"]])
            self.assertEqual(plan["holds"], ["checkout", "recommend"])
            self.assertEqual(plan["jobs"]["copy"]["specialist"], "bea")
            self.assertIn("checkout", plan["jobs"]["recommend"]["reason"])
            self.assertEqual(plan["jobs"]["optional"]["status"], "blocked")
        solo = self.plan(jobs, solo=True)
        self.assertEqual(solo["waves"], [])
        self.assertEqual(solo["holds"], ["checkout", "copy", "recommend"])
        self.assertEqual(self.plan(jobs, only=[])["ready"], [])
        self.assertFalse((self.home / ".rigger").exists())

    def test_preserve_named_choice_and_replan_from_fresh_evidence(self):
        jobs = {"first": need("offer", specialist="bea"),
                "next": need("billing", after=["first"])}
        self.assertEqual(self.plan(jobs)["waves"], [["first"], ["next"]])
        for people in ({"alex": self.people["alex"]}, {"bea": {"billing": "Other work"}}):
            plan = self.plan(jobs, people)
            self.assertEqual(plan["holds"], ["first", "next"])
            self.assertNotIn("specialist", plan["jobs"]["first"])
        self.assertEqual(self.plan(jobs)["jobs"]["first"]["specialist"], "bea")

    def test_independence_and_required_work_take_priority(self):
        jobs = {"advice": need("offer", independent=True, advisory=True),
                "proof": need("billing"), "recommend": need("decision", after=["proof"])}
        result = self.plan(jobs, exclude=["bea"])
        self.assertEqual(result["holds"], [])
        self.assertEqual(result["waves"], [["proof"], ["recommend"]])
        self.assertIn("independent", result["jobs"]["advice"]["reason"])
        jobs["advice"]["advisory"] = False
        self.assertEqual(self.plan(jobs, exclude=["bea"])["holds"], ["advice"])

    def test_prior_authors_are_ineligible_on_resume_even_if_requested(self):
        jobs = {"review": need("offer", independent=True, authors=["alex"]),
                "decision": need("decision", after=["review"])}
        self.assertEqual(self.plan(jobs)["jobs"]["review"]["specialist"], "bea")
        jobs["review"]["specialist"] = "alex"
        blocked = self.plan(jobs)
        self.assertEqual(blocked["holds"], ["decision", "review"])
        self.assertIn("author", blocked["jobs"]["review"]["reason"])
        self.assertEqual(blocked["ready"], [])

    def test_reject_malformed_or_unorderable_briefs(self):
        base = dict(decision="Review", needs={"a": need("offer")}, specialists=self.people)
        for change in (dict(needs={"a": need("offer", after=["missing"])}),
                       dict(needs={"a": need("x", after=["b"]), "b": need("y", after=["a"])}),
                       dict(needs={"a": need("offer", independent="true")}),
                       dict(needs={"a": need("offer", authors="alex")}),
                       dict(needs={"a": need("offer", after=["a"])}),
                       dict(specialists={"alex": {"offer": " "}}), dict(solo=1),
                       dict(exclude="alex"), dict(only=[None]), dict(approve=True),
                       dict(specialists={"s"+str(i): {} for i in range(65)}),
                       dict(needs={"a"+str(i): need("x") for i in range(13)})):
            with self.subTest(change=change):
                self.call(script="participation", data=dict(base, **change), ok=False)
        self.assertIn("duplicate", self.call(script="participation", data='{"solo":true,"solo":false}', ok=False))
        self.assertIn("256 KiB", self.call(script="participation", data=" " * 262145, ok=False))
        self.assertFalse((self.home / ".rigger").exists())
