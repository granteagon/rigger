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


class TransferTest(CurationCase):
    def packet(self):
        choice = self.choice()
        selected = self.curate("select", choice)
        package = {"id": "loan-review", "workflow": "check-loans", "optional": ["voice-review"],
                   "sources": {"loans": "How many days overdue is each loan?"},
                   "example": "Prepare a list of overdue books for the librarian.",
                   "credit": {"author": "Fixture librarian", "origin": "Original invented records",
                              "terms": "Synthetic test permission for redistribution."},
                   "fixture": {"synthetic": True, "rule": "at-least", "limit": 7, "metric": "days overdue",
                               "needs_permission": {"approver": "librarian", "action": "contact-borrowers"},
                               "records": [{"item": "Atlas", "value": 7}, {"item": "Guide", "value": 6}],
                               "expected": ["Atlas"]}}
        return dict(choice=choice, selection=selected["selection"], package=package,
                    fresh={"records": [{"item": "Map", "value": 8}, {"item": "Novel", "value": 5}],
                           "expected": ["Map"]},
                    review={"audience": "Test recipients", "privacy": True, "redistribution": True,
                            "independent": True, "data_only": True, "matches_check": True})

    def test_clean_transfer(self):
        self.decide()
        packet = self.packet()
        before = self.state()
        preview = self.curate("export", packet)
        self.assertNotEqual(packet["selection"], preview["digest"])
        self.assertTrue(preview["review_required"])
        self.assertIn("Fixture librarian", preview["diff"])
        self.assertIn("Atlas", preview["diff"])
        proof = preview["clean_check"]
        self.assertTrue(proof["valid"])
        self.assertEqual(proof["comparison"]["without"], ["Map", "Novel"])
        self.assertEqual(proof["comparison"]["with"], ["Map"])
        self.assertEqual(proof["comparison"]["counterexample"], ["Novel"])
        caps = proof["capabilities"]
        self.assertTrue(caps["matched"]["ready"])
        self.assertEqual(caps["unavailable"]["missing_required"], ["table-reader"])
        self.assertFalse(caps["unavailable"]["ready"])
        self.assertTrue(caps["required_only"]["ready"])
        self.assertEqual(caps["required_only"]["missing_optional"], ["voice-review"])
        self.curate("export", packet, "--approve", packet["selection"], ok=False)
        out = self.curate("export", packet, "--approve", preview["digest"])
        self.assertEqual(set(out), {"manifest", "fixture", "credit"})
        self.assertIn(self.wording["technique"], out["manifest"]["verification"])
        self.assertIn(proof["comparison"]["check"], out["manifest"]["verification"])
        self.assertEqual(out["manifest"]["required"], ["table-reader"])
        self.assertEqual(out["manifest"]["optional"], ["voice-review"])
        self.assertEqual(out["fixture"]["authority"], "draft-only")
        for private in (self.space, "XY-98411", "donor-894-skill", "/Users", "violet voice", "sunflower",
                        "private authorization", packet["selection"], preview["digest"], "Test recipients"):
            self.assertNotIn(private, json.dumps(out))
        self.assertEqual(before, self.state())
        self.assertFalse((self.home / ".rigger/blueprints").exists())
        self.assertEqual(list((self.home / ".rigger/workspaces").iterdir()), [self.base])
        with tempfile.TemporaryDirectory() as other:
            self.home = Path(other).resolve()
            self.env["HOME"] = str(self.home)
            self.pkg = self.home / "clean/rigger"
            shutil.copytree(Path(__file__).resolve().parents[1] / "skills/rigger", self.pkg)
            def exchange(*args, data=None):
                return self.call(*args, script="exchange", data=data)
            add = exchange("add", data=out)
            self.assertFalse((self.home / ".rigger").exists())
            exchange("add", "--apply", add["digest"], data=out)
            sample = exchange("demo", "loan-review")
            self.assertEqual(sample["first"]["draft"], ["Atlas"])
            self.assertEqual(sample["first"]["held"], ["Guide"])
            self.assertFalse(sample["action_authorized"])
            missing = exchange("use", "loan-review", data={"connections": ["loans"]})
            self.assertFalse(missing["ready"])
            inventory = {"connections": ["loans"], "skills": {"table-reader": "local-equivalent"}}
            ready = exchange("use", "loan-review", data=inventory)
            self.assertTrue(ready["ready"])
            self.assertEqual(ready["missing_optional"], ["voice-review"])
            self.assertEqual(ready["activations"], [])
            self.space = exchange("use", "loan-review", "--apply", ready["digest"], data=inventory)["workspace"]
            run = self.start("check-loans")
            self.assertEqual(run["selection"]["specialists"], inventory["skills"])
            self.assertFalse(run["knowledge"]["decisions"])
            self.assertFalse(run["selection"]["resources"])

    def test_review_and_redaction(self):
        self.decide()
        packet = self.packet()
        for key in ("privacy", "redistribution", "independent", "data_only", "matches_check"):
            with self.subTest(key=key):
                altered = deepcopy(packet)
                altered["review"][key] = False
                blocked = self.curate("export", altered)
                self.assertTrue(blocked["unresolved"])
                self.assertNotIn("digest", blocked)
                self.curate("export", altered, "--approve", "fake", ok=False)
        for copied in ("XY-98411", "donor-894-skill", "Restricted decision sunflower", "Private sample violet voice",
                       "/Users/private/orders.csv", "api_key=very-secret", self.space, "Run a command"):
            with self.subTest(marker=copied):
                altered = deepcopy(packet)
                altered["package"]["example"] = "Copied " + copied
                self.assertNotIn(copied, self.curate("export", altered, ok=False))
        altered = deepcopy(packet)
        altered["package"]["sources"] = {"donor-894-skill": "Which item?"}
        self.curate("export", altered, ok=False)
        packet["package"]["credit"]["terms"] = "pending"
        self.assertNotIn("digest", self.curate("export", packet))

    def test_fresh_control_and_validation(self):
        packet = self.packet()
        for change in ({"expected": ["Novel"]}, {"records": [{"item": "Map", "value": 8}]},
                       {"records": [{"item": "Atlas", "value": 5}, {"item": "Map", "value": 7}]}):
            altered = deepcopy(packet)
            altered["fresh"].update(change)
            self.curate("export", altered, ok=False)
        for values in ({"id": "engineering"}, {"workflow": "review-checks"},
                       {"optional": ["postinstall"]}, {"script": "run"}):
            altered = deepcopy(packet)
            altered["package"].update(values)
            self.curate("export", altered, ok=False)
        packet["package"]["fixture"]["synthetic"] = False
        self.curate("export", packet, ok=False)

    def test_revocation_before_export(self):
        self.decide()
        packet = self.packet()
        digest = self.curate("export", packet)["digest"]
        self.decide(revision=2, status="revoked")
        self.curate("export", packet, "--approve", digest, ok=False)

    def test_other_comparisons(self):
        packet = self.packet()
        for name in ("packing", "customer-care", "saas-company"):
            with self.subTest(name=name):
                fixture = json.loads((self.pkg / "fixtures" / (name + ".json")).read_text())
                for field in ("schema", "blueprint", "version", "authority", "sources"):
                    del fixture[field]
                settlement = fixture["rule"] == "settlements"
                technique = ("Count distinct settlements." if settlement else "Explain all holds.")
                wording = packet["choice"]["wording"]
                wording.update(trigger="Review orders.", technique=technique, verification="Check the draft.",
                               failure_case="A repeated notice needs review." if settlement else "Do not omit a reason.",
                               limits="Keep the decision with the owner.")
                packet["selection"] = self.curate("select", packet["choice"])["selection"]
                packet["package"].update(id="order-study", workflow="order-study-review",
                                         sources={"orders": "Which orders need review?"},
                                         fixture=fixture, example="Prepare the order review.")
                fresh = deepcopy(fixture["records"])
                for row in fresh:
                    row["item"] = "new-" + row["item"]
                    for event in row.get("events", []):
                        for key in event.keys() - {"state"}:
                            event[key] = "new-" + event[key]
                expected = fixture["expected"]
                if name == "customer-care":
                    expected = ["new-" + line for line in expected]
                packet["fresh"] = dict(records=fresh, expected=expected)
                result = self.curate("export", packet)["clean_check"]["comparison"]
                if settlement:
                    self.assertEqual((result["without"], result["with"]), ("unresolved", "refund-review"))
                else:
                    self.assertEqual(set(result["without"]), set(result["with"]))
                    self.assertTrue(all(result["with"].values()))

    def test_team_comparisons(self):
        packet = self.packet()
        for name in ("social-media-team", "engineering-department", "trading-floor"):
            with self.subTest(name=name):
                manifest = json.loads((self.pkg / "blueprints" / (name + ".json")).read_bytes())
                fixture = json.loads((self.pkg / "fixtures" / (name + ".json")).read_bytes())
                for field in ("schema", "blueprint", "version", "authority", "sources"):
                    del fixture[field]
                packet["choice"]["wording"] = dict(trigger=manifest["workflow"]["purpose"],
                    capability=manifest["required"][0], technique=manifest["learning"],
                    verification=manifest["verification"][0], failure_case=manifest["verification"][1],
                    limits=manifest["verification"][2])
                packet["selection"] = self.curate("select", packet["choice"])["selection"]
                packet["package"].update(id="team-study", workflow="team-study-review",
                    sources=manifest["sources"], optional=manifest["optional"],
                    fixture=fixture, example=manifest["examples"][0])
                fresh = deepcopy(fixture["records"])
                for row in fresh:
                    row["item"] = "new-" + row["item"]
                packet["fresh"] = dict(records=fresh, expected=fixture["expected"])
                if name == "social-media-team":
                    fresh[1]["benefit"] = "See your next shift in the handover list."
                elif name == "engineering-department":
                    fresh[1]["api"]["revision"] = fresh[1]["tests"]["api"]["revision"] = "api-101"
                else:
                    fresh[1]["positions"][0].update(opening=10, blotter=24)
                    packet["fresh"]["expected"] = [[112, 35], [24, None]]
                proof = self.curate("export", packet)["clean_check"]["comparison"]
                self.assertEqual(proof["check"], manifest["learning"])
                if name == "social-media-team":
                    self.assertIn("best update", proof["without"])
                    self.assertIn("handover list", proof["with"])
                    fresh[1]["style"] = "playful"
                elif name == "engineering-department":
                    self.assertEqual((proof["without"], proof["with"]), ("eligible for review", "hold"))
                    fresh[1]["tests"]["api"]["revision"] = "stale"
                else:
                    self.assertEqual((proof["without"], proof["with"]), (31, 24))
                    fresh[1]["positions"][0]["fills"].pop()
                self.curate("export", packet, ok=False)

    def test_approval_bound_to_source_and_packet(self):
        packet = self.packet()
        token = self.curate("export", packet)["digest"]
        for section, key, value in (("package", "example", "Different case"),
                                    ("review", "audience", "New readers"),
                                    ("selection", None, "no-selection")):
            altered = deepcopy(packet)
            if key:
                altered[section][key] = value
            else:
                altered[section] = value
            self.curate("export", altered, "--approve", token, ok=False)
        source = packet["choice"]["nomination"]["after"][0]
        path = self.base / "runs" / source.split("/")[1] / "00000002.json"
        original = path.read_bytes()
        path.write_text(json.dumps(dict(json.loads(original), content="edited source")))
        self.curate("export", packet, "--approve", token, ok=False)
        path.write_bytes(original)
        self.call("revise", self.space, 1, data=self.spec)
        self.curate("export", packet, "--approve", token, ok=False)
