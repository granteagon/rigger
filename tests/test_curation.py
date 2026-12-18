"""Opt-in practice selection and clean recipient journeys, using only invented records."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile

from test_workspace import WorkspaceCase


class CurationCase(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = ""
        self.spec = {"name": "Private desk", "factories": {"shop": {"owner": "Private operator"}},
                     "specialists": {"reader": "donor-894-skill"},
                     "workflows": {"sort": {"factory": "shop", "purpose": "Private collection list",
                                            "specialists": ["reader"]},
                                   "intake": {"factory": "shop", "purpose": "Receive",
                                              "handoffs": {"sort": "Reviewed summary"}}}}
        self.create(self.spec)
        self.wording = dict(trigger="Review overdue loan reminders.", technique="Check the number of days overdue.",
                            capability="table-reader", verification="Include loans at least seven days overdue.",
                            failure_case="A six-day loan stays on hold.", limits="Ask the librarian about exceptions.")

    def curate(self, op, packet, *args, ok=True):
        return self.call(op, self.space, "sort", *args, script="curate", data=packet, ok=ok)

    def state(self):
        return {p.relative_to(self.base): p.read_bytes() for p in self.base.rglob("*") if p.is_file()}

    def decide(self, **changes):
        row = dict(id="local-rule", revision=1, owner="shop", subject="rule",
                   value="Restricted decision sunflower", audience=["sort"], status="approved",
                   scope="shared", evidence="private decision memo", approval="private authorization")
        row.update(changes)
        token = self.call("decide", self.space, data=row)["preview"]
        self.call("decide", self.space, "--approve", token, "--broaden", data=row)

    def finish(self, result="pass", practice=True, private=False, job="loans", key=None, extra=None):
        key = key or self.start("sort", "Internal order XY-98411")["run"]
        self.call("save", key, 1, "evidence", data="/Users/private/orders.csv")
        self.call("save", key, 2, "draft", data="Private sample violet voice")
        observed = [dict(check="accuracy", result=result)]
        if practice:
            observed.append(dict(check="age", result="pass", role="reader"))
        if extra:
            observed.append(dict(check=extra, result="pass"))
        trace = dict(skills=["reader"] if practice else [], decisions={"local-rule": 1} if private else {},
                     outcome="ready", holds=[], job=job, observations=observed)
        self.call("save", key, 3, "reviewed", "--trace", data=dict(summary="private review", checks={}, trace=trace))
        self.call("save", key, 4, "learning", data="Private conclusion")
        return key

    def nomination(self):
        return dict(job="loans", criterion="accuracy", before=[self.finish("fail", False)],
                    after=[self.finish(), self.finish()])

    def choice(self):
        nomination = self.nomination()
        report = self.curate("nominate", nomination)
        candidate = next(x for x in report["shortlist"] if x["kind"] == "check")
        return dict(nomination=nomination, candidate=candidate["candidate"], wording=self.wording)


class PracticeTest(CurationCase):
    def test_comparison(self):
        packet = self.nomination()
        missed = self.finish("fail")
        other = self.finish(job="different")
        lucky = self.finish(extra="one-off")
        packet["after"] += [missed, other, lucky]
        before = self.state()
        result = self.curate("nominate", packet)
        self.assertEqual({item["kind"] for item in result["shortlist"]}, {"skill", "check"})
        for item in result["shortlist"]:
            self.assertTrue(set(self.wording) <= item.keys())
            self.assertEqual(item["before"]["corrections"], packet["before"])
            self.assertEqual(item["after"]["exceptions"], [missed])
            self.assertEqual(len(item["after"]["passed"]), 3)
            self.assertIn("reviewer", item["uncertainty"])
            self.assertTrue(item["other_practices"])
        self.assertIn("one-off", json.dumps(result["excluded"]))
        self.assertIn(other, json.dumps(result["excluded"]))
        self.assertNotIn("violet voice", json.dumps(result))
        self.assertEqual(before, self.state())
        self.assertFalse(self.curate("nominate", dict(packet, before=[self.finish("pass", False)]))["shortlist"])

    def test_scope_and_owners(self):
        packet = self.nomination()
        expected = self.curate("nominate", packet)
        # An unselected, broken history must never be traversed.
        unrelated = self.start("intake")["run"]
        (self.base / "runs" / unrelated.split("/")[1] / "00000000.json").unlink()
        self.assertEqual(expected, self.curate("nominate", packet))
        for key in (self.start("intake")["run"], self.start("sort")["run"], packet["before"][0],
                    packet["after"][0], "../outside"):
            self.curate("nominate", dict(packet, after=packet["after"] + [key]), ok=False)
        original = self.space
        self.create(self.spec)
        self.curate("nominate", packet, ok=False)
        own = self.nomination()
        self.assertTrue(self.curate("nominate", own)["shortlist"])
        self.assertNotIn(original, json.dumps(self.curate("nominate", own)))

    def test_private_success_and_recheck(self):
        self.decide()
        packet = self.nomination()
        dependent = self.finish(private=True, extra="secret-check")
        packet["after"].append(dependent)
        report = self.curate("nominate", packet)
        self.assertIn("private context", json.dumps(report["excluded"]))
        self.assertNotIn("sunflower", json.dumps(report))
        self.assertFalse(self.curate("nominate", dict(packet, after=[dependent]))["shortlist"])
        selected = dict(nomination=packet, candidate=report["shortlist"][0]["candidate"], wording=self.wording)
        self.assertTrue(self.curate("select", selected)["selection"])
        self.decide(revision=2, status="revoked")
        self.curate("select", selected, ok=False)
        self.curate("nominate", packet, ok=False)

    def test_handoff(self):
        def receive():
            key = self.start("intake")["run"]
            self.review(key)
            child = self.call("handoff", key, "sort", data=self.brief)["run"]
            return self.finish(practice=False, key=child)
        packet = dict(job="loans", criterion="accuracy", before=[self.finish("fail", False)],
                      after=[receive(), receive()])
        result = self.curate("nominate", packet)
        self.assertEqual([item["kind"] for item in result["shortlist"]], ["handoff"])
        self.assertNotIn("Reviewed summary", json.dumps(result))

    def test_select_edit_reject(self):
        choice = self.choice()
        before = self.state()
        selected = self.curate("select", choice)
        self.assertEqual(selected["wording"], self.wording)
        self.assertNotIn("manifest", selected)
        change = deepcopy(choice)
        change["wording"]["limits"] = "Require a separate review."
        self.assertNotEqual(selected["selection"], self.curate("select", change)["selection"])
        self.assertEqual(before, self.state())
        choice.pop("wording")
        self.assertEqual(self.curate("reject", choice)["rejected"], choice["candidate"])
        self.curate("select", change, ok=False)
        self.assertIn("declined", json.dumps(self.curate("nominate", choice["nomination"])["excluded"]))
        self.assertEqual(self.call("structure", self.space)["revision"], 1)
