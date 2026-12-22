"""Exercise discovery from an installed copy, without a workspace or chat access."""
import json

from test_workspace import WorkspaceCase


def packet():
    return dict(project="studio", mode="deep", coverage=[
        dict(project="studio", source="call", origin="owner", revision="Dec 10", state="read"),
        dict(project="studio", source="notes", origin="assistant", revision="v2", state="read"),
        dict(project="studio", source="audit", origin="observation", revision="v3", state="read")],
        entries=[dict(subject="promise", kind="standard", intent="Private founder wording",
                      interpretation="Explain the obstacle in every ad.",
                      reason="Viewers may see just one ad.", scope="Acquisition ads",
                      exceptions="Leave recovery instructions alone.",
                      check="Identify the exact words in each placement.",
                      readers=["web", "social"], sources=["call"])])


class ProjectBriefTest(WorkspaceCase):
    def test_owner_words_survive_repeated_summaries(self):
        data = packet()
        accounts = ["Customers think backup alone solves the problem.",
                    "One ad in the series can explain it.",
                    "A viewer was shown only the other ad."]
        for source, account in zip(data["coverage"], accounts):
            source["account"] = account
        entry = data["entries"][0]
        entry.update(sources=["call", "notes", "notes", "audit"],
                     question="Does the requirement apply per ad or per campaign?")
        view = self.call("preview", script="project_brief", data=data)
        self.assertEqual(view["proposals"], [])
        self.assertEqual(len(view["questions"]), 1)
        self.assertEqual(view["questions"][0]["intent"], "Private founder wording")
        self.assertEqual(view["questions"][0]["sources"], ["call", "notes", "audit"])
        self.assertEqual([r["origin"] for r in view["overview"]["coverage"]],
                         ["owner", "assistant", "observation"])
        self.assertEqual([r["account"] for r in view["overview"]["coverage"]], accounts)
        self.assertFalse((self.home / ".rigger").exists())

    def test_current_facts_and_gaps_are_never_standards(self):
        data = packet()
        data["coverage"][1]["state"] = "partial"
        data["coverage"][2]["binding"] = dict(
            source="audit", reader="catalog", scope="plans", question="Current fee?",
            state="observed", evidence="rate sheet", conflict="ask",
            freshness={"revision": "v3", "required": "v4"})
        data["as_of"] = "2026-12-21T12:00:00Z"
        data["entries"][0].update(kind="observation", sources=["audit"])
        result = self.call("preview", script="project_brief", data=data)
        self.assertEqual(result["proposals"], [])
        self.assertEqual([g["source"] for g in result["gaps"]], ["notes", "audit"])
        self.assertEqual(result["gaps"][-1]["freshness"], "wrong revision")
        data["coverage"][2]["binding"]["freshness"]["required"] = "v3"
        report = self.call("preview", script="project_brief", data=data)
        self.assertEqual(report["overview"]["context"][0]["kind"], "observation")
        self.assertEqual(report["proposals"], [])

    def test_ambiguous_or_incomplete_evidence(self):
        data = packet()
        data["coverage"][0]["state"] = "unavailable"
        self.assertFalse(self.call("preview", script="project_brief", data=data)["proposals"])
        data = packet()
        data["entries"][0]["sources"] = ["notes"]
        view = self.call("preview", script="project_brief", data=data)
        self.assertTrue(view["questions"])
        self.assertFalse(view["proposals"])

    def test_reject_malformed_or_mixed_projects(self):
        data = packet()
        mixed = packet()
        mixed["coverage"][0]["project"] = "another"
        for case in (mixed, dict(data, mode="save"), dict(data, approval="pasted"),
                     dict(data, entries=[dict(data["entries"][0], sources=["unknown"])]),
                     '{"project":"a","project":"b"}', dict(data, coverage=[None]),
                     dict(data, entries=[dict(data["entries"][0], subject=[])])):
            self.call("preview", script="project_brief", data=case, ok=False)
        self.assertFalse((self.home / ".rigger").exists())

    def test_progressive_review_stays_transient(self):
        empty = dict(project="studio", mode="new", coverage=[], entries=[])
        start = self.call("preview", script="project_brief", data=empty)
        self.assertEqual(start["questions"] + start["proposals"] + start["gaps"], [])
        data = packet()
        entry = data["entries"][0]
        entry.update(kind="hypothesis", question="Will first-time buyers understand this?")
        data["coverage"].append(dict(project="studio", source="older", origin="document",
                                     revision="archive-page-2", state="unavailable"))
        deep = self.call("preview", script="project_brief", data=data)
        self.assertEqual(deep["questions"], [entry])
        self.assertEqual(deep["gaps"], [{"source": "older", "coverage": "unavailable"}])
        self.assertFalse(deep["proposals"])
        entry.update(kind="history")
        del entry["question"]
        data["mode"] = "refresh"
        current = self.call("preview", script="project_brief", data=data)
        self.assertEqual(current["overview"]["context"], [entry])
        self.assertFalse(current["proposals"])
        self.assertFalse((self.home / ".rigger").exists())

    def test_repository_preview_is_private_and_worktree_aware(self):
        import subprocess
        root, _ = self.repo("shop")
        self.call("repository", script="project_brief", cwd=root, ok=False)
        state = root / ".git/rigger"
        self.assertFalse(state.exists())
        skill = state / "skills/ship"
        skill.mkdir(parents=True)
        (state / "data").mkdir()
        (skill / "SKILL.md").write_text("Keep custom workflow")
        (skill / "catalog.md").write_text("Use data/rules.md for private print decisions")
        (state / "data/rules.md").write_text("PRIVATE-DO-NOT-EXPORT")
        info = dict(mode="private", delivery_skill="skills/ship/SKILL.md",
                    specialist_catalog=dict(anchor="state", path="skills/ship/catalog.md",
                                            note="PRIVATE owner evidence"), data_root="data")
        (state / "factory.json").write_text(json.dumps(info))
        other = self.home / "second"
        subprocess.run(["git", "-C", root, "worktree", "add", "-q", "--detach", other],
                       check=True, env=self.env)
        before = {p: p.read_bytes() for p in state.rglob("*") if p.is_file()}
        one = self.call("repository", script="project_brief", cwd=other)
        self.assertEqual(one, self.call("repository", script="project_brief", cwd=root))
        self.assertEqual(one["catalog"], {"anchor": "state", "path": "skills/ship/catalog.md"})
        self.assertNotIn("PRIVATE", json.dumps(one))
        self.assertEqual(before, {p: p.read_bytes() for p in state.rglob("*") if p.is_file()})
        self.assertFalse((self.home / ".rigger").exists())
        (skill / "catalog.md").unlink()
        (skill / "catalog.md").symlink_to(state / "data/rules.md")
        self.call("repository", script="project_brief", cwd=root, ok=False)

    def test_incremental_review_never_promotes_a_finding(self):
        from copy import deepcopy
        old = dict(project="studio", reader="social", decisions={"promise": 1},
                   coverage=[dict(project="studio", source="terms", origin="document",
                                  state="read", revision="1", binding=dict(
                                      question="Price?", reader="billing", source="terms",
                                      evidence="private invoice", state="observed", scope="price",
                                      conflict="owner", freshness=dict(
                                          observed_at="2026-12-20T10:00:00Z", max_age_minutes=60)))],
                   as_of="2026-12-20T10:10:00Z")
        def compare(previous, current, ok=True):
            return self.call("review", script="project_brief",
                             data=dict(previous=previous, current=current), ok=ok)
        self.assertEqual(compare(old, old), dict(changed=[], disputed=[], stale=[], proposals=[]))
        self.assertTrue(compare(None, old)["stale"])
        missing = deepcopy(old)
        missing["as_of"] = "2026-12-22T10:10:00Z"
        del missing["coverage"][0]["binding"]
        self.assertEqual([r["id"] for r in compare(old, missing)["stale"]], ["terms"])
        new = deepcopy(old)
        new.update(as_of="2026-12-20T12:10:00Z", decisions={"promise": 2},
                   findings=[dict(subject="format", kind="exception", reason="Today only"),
                             dict(subject="market", kind="dispute", reason="New research disagrees"),
                             dict(subject="offer", kind="correction", reason="Ask before changing")])
        new["coverage"][0]["revision"] = "2"
        result = compare(old, new)
        self.assertEqual([r["id"] for r in result["changed"]], ["promise", "terms"])
        self.assertEqual([r["id"] for r in result["stale"]], ["terms"])
        self.assertEqual([r["id"] for r in result["disputed"]], ["market"])
        self.assertEqual([r["id"] for r in result["proposals"]], ["offer"])
        self.assertNotIn("private invoice", json.dumps(result))
        for setting in (dict(learning="off"), dict(frozen=True)):
            held = compare(old, dict(new, **setting))
            self.assertEqual(held["proposals"], [])
            self.assertEqual(held["stale"], result["stale"])
        compare(old, dict(new, reader="another"), False)
        compare(old, dict(new, project="another"), False)
        compare(old, dict(new, decisions={"promise": True}), False)
        removed = compare(old, dict(old, decisions={}, coverage=[]))
        self.assertEqual(removed["changed"][0]["after"], None)
        self.assertTrue(removed["stale"])
        self.assertFalse((self.home / ".rigger").exists())
