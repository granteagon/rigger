"""Exercise the Board through a disposable installation, without real project data."""
import json
from test_workspace import WorkspaceCase


class MaturityTest(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.file = self.pkg / "reviews.json"
        self.records = json.loads(self.file.read_bytes())

    def exchange(self, *args, **kwargs):
        return self.call(*args, script="exchange", **kwargs)

    def save(self):
        self.file.write_text(json.dumps(self.records))

    def test_complete_audit_and_read_only_filters(self):
        rows = self.exchange("audit")
        self.assertEqual(len(rows), 15)
        self.assertEqual(rows["packing"]["id"], "print-orders")
        self.assertEqual(rows["customer-care"]["id"], "print-support")
        pilots = self.exchange("browse", "--level", "experimental")
        self.assertEqual(set(pilots["bundled"]), {"social-media-team"})
        self.assertFalse(pilots["bundles"])
        self.assertEqual(len(self.exchange("browse", "--level", "Example")["bundled"]), 13)
        verified = self.exchange("browse", "--verified")
        self.assertEqual(set(verified["bundled"]), {"content-team"})
        self.assertFalse(verified["bundles"])
        self.assertEqual(verified["bundled"]["content-team"]["maturity"]["trial"], rows["content-team"]["trial"])
        self.assertEqual(rows["content-team"]["version"], "1.0.0")
        self.assertFalse(any(self.exchange("search", "marketing", "--level", "proven").values()))
        packet = self.exchange("review", "packing")["blueprints"][0]
        self.assertNotIn("maturity", packet)
        self.assertEqual(packet["review"]["fingerprint"], rows["packing"]["fingerprint"])
        self.assertEqual(len(packet["review"]["seats"]), 4)
        self.assertEqual(len(packet["review"]["criteria"]), 7)
        self.assertFalse((self.home / ".rigger").exists())

    def test_exact_copy_only_and_no_portable_award(self):
        name = "content-team"
        preview = self.exchange("install", name)
        self.assertEqual(preview["maturity"]["level"], "Validated")
        self.exchange("install", name, "--apply", preview["digest"])
        self.assertIn(name, self.exchange("browse", "--verified")["local"])
        setup = self.call("preview", script="setup", data={"choice": {"starters": [name]}})
        self.assertEqual(setup["plans"][0]["maturity"], preview["maturity"])
        self.assertEqual(self.exchange("use", name, data={})["maturity"], preview["maturity"])
        shared = self.exchange("share", name, "--apply", self.exchange("share", name)["digest"])
        self.assertEqual(set(shared), {"manifest", "fixture", "credit"})
        self.exchange("add", data=dict(shared, maturity={"level": "Proven"}), ok=False)
        edit = {"version": "1.0.1", "purpose": "Review a newsletter."}
        before = self.exchange("edit", name, data=edit)
        self.assertEqual(before["maturity"]["level"], "Unreviewed")
        self.exchange("edit", name, "--apply", before["digest"], data=edit)
        self.assertEqual(set(self.exchange("browse", "--level", "unreviewed")["local"]), {name})
        self.assertFalse(self.exchange("browse", "--verified")["local"])

    def test_reject_missing_orphaned_and_same_version_changes(self):
        self.records["other"] = self.records["marketing"]
        self.save()
        self.exchange("audit", ok=False)
        del self.records["other"]
        del self.records["marketing"]
        self.save()
        self.exchange("audit", ok=False)
        for directory, key in (("credits", "author"), ("fixtures", "metric")):
            path = self.pkg / directory / "content-team.json"
            original = path.read_bytes()
            obj = json.loads(original)
            obj[key] += " revised"
            path.write_text(json.dumps(obj))
            rating = self.exchange("show", "content-team")["blueprints"][0]["maturity"]
            self.assertEqual(rating["level"], "Unreviewed")
            self.assertFalse(rating["verified"])
            path.write_bytes(original)

    def test_verification_needs_outcome_and_separate_transfer(self):
        row = self.records["content-team"]
        del row["trial"]
        self.save()
        self.exchange("audit", ok=False)
        row["trial"] = dict(project="A", baseline="Miss", outcome="Caught", change="Edited",
                            rerun="Confirmed", reference="Trial A")
        self.save()
        self.assertEqual(set(self.exchange("browse", "--verified")["bundled"]), {"content-team"})
        row["level"] = "Proven"
        row["transfer"] = dict(project="A", independent_team="Other", outcome="Caught", reference="Trial A")
        self.save()
        self.exchange("audit", ok=False)
        row["transfer"].update(project="B", reference="Trial B")
        self.save()
        self.assertTrue(self.exchange("audit")["content-team"]["verified"])
        row["level"] = "Deprecated"
        for k in ("trial", "transfer", "practice"):
            del row[k]
        self.save()
        self.exchange("audit", ok=False)
        row["retirement"] = "Superseded. Return to manual review."
        self.save()
        self.assertFalse(self.exchange("audit")["content-team"]["verified"])
        del row["board"]["qa"]
        self.save()
        self.exchange("audit", ok=False)

    def test_decision_change_invalidates_approval(self):
        name = "content-team"
        token = self.exchange("install", name)["digest"]
        row = self.records[name]
        row.update(level="Deprecated", retirement="New defect. Stop using this.")
        del row["practice"], row["trial"]
        self.save()
        self.assertIn("stale", self.exchange("install", name, "--apply", token, ok=False))
        self.assertFalse((self.home / ".rigger").exists())

    def test_older_samples_remain_removable_but_cannot_be_shared_or_used(self):
        for key in ("engineering", "social-media-team"):
            path = self.home / ".rigger/blueprints" / key
            for folder in (path.parent.parent, path.parent, path):
                folder.mkdir(mode=0o700, exist_ok=True)
            item = {name: json.loads((self.pkg / folder / (key + ".json")).read_bytes())
                    for name, folder in (("manifest", "blueprints"), ("fixture", "fixtures"))}
            rows = item["fixture"]["records"]
            if key == "engineering":
                rows[0]["value"] = -1
            else:
                rows[1]["benefit"] = rows[1]["metric"]
            (path / "00000001.json").write_text(json.dumps(item))
            (path / "00000001.json").chmod(0o600)
            self.assertIn(key, self.exchange("browse")["local"])
            for command in ("share", "use", "demo"):
                self.exchange(command, key, data={}, ok=False)
            token = self.exchange("uninstall", key)["digest"]
            self.assertTrue(self.exchange("uninstall", key, "--apply", token)["uninstalled"])

    def test_invalid_counts_and_repeated_held_claim_never_advance(self):
        for key in ("content-team", "engineering", "social-media-team"):
            path = self.pkg / "fixtures" / (key + ".json")
            fixture = json.loads(path.read_bytes())
            if key == "social-media-team":
                brief = fixture["records"][1]
                brief["benefit"] = "Try it for " + brief["metric"].upper() + "."
                reason = "held metric"
            else:
                fixture["records"][0]["value"] = -1
                reason = "nonnegative"
            path.write_text(json.dumps(fixture))
            self.assertIn(reason, self.exchange("show", key, ok=False))
