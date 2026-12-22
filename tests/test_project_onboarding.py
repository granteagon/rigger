"""Blind scoring and isolated retrieval for the project knowledge pilot."""
import json
from pathlib import Path
import runpy
import unittest


HERE = Path(__file__).resolve().parents[1] / "examples/project-knowledge"


class OnboardingTest(unittest.TestCase):
    def test_writing_packets_match_blind_review(self):
        study = runpy.run_path(str(HERE / "replay.py"))
        samples = json.loads((HERE / "writing.json").read_bytes())
        for mode in ("open", "checked"):
            self.assertEqual(samples[mode].keys(), study["ORDER"].keys())
            for trial, sample in samples[mode].items():
                packet = study["open_packet"](trial, checked=mode == "checked")
                self.assertEqual(study["fingerprint"](packet), sample["packet_sha256"])
                self.assertEqual(len(sample["reply"]["ads"]), 2)
        self.assertEqual(samples["checked"]["approved"]["failed"], [])

    def test_correct_citation_cannot_rescue_wrong_ad(self):
        study = runpy.run_path(str(HERE / "replay.py"))
        answers = dict(study["KEY"], ferry="A")
        result = study["score"](answers, ["access@1"], ["access@1"])
        self.assertTrue(result["citations_match"])
        self.assertEqual(result["corrections"], ["ferry"])
        self.assertFalse(result["passed"])

    def test_replay_and_controls(self):
        study = runpy.run_path(str(HERE / "replay.py"))
        capture = json.loads((HERE / "observed.json").read_bytes())
        results = study["replay"](capture)
        self.assertEqual(len(results), 3)
        self.assertTrue(results["approved"]["passed"])
        self.assertTrue(all(r["citations_match"] for r in results.values()))
        capture["approved"]["packet"]["task"] = "different question"
        with self.assertRaisesRegex(ValueError, "changed"):
            study["replay"]({"approved": capture["approved"]})
