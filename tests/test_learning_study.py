"""Regenerate actual workspace recall before comparing captured fresh-session drafts."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "examples/learning-study"
spec = importlib.util.spec_from_file_location("learning_study", ROOT / "replay.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


class LearningStudyTest(unittest.TestCase):
    def setUp(self):
        self.capture = json.loads((ROOT / "observed.json").read_bytes())

    def test_fresh_sessions_recall_corrections_and_controls(self):
        self.assertEqual(set(self.capture), set(study.TRIALS))
        results = study.replay(study.TRIALS, self.capture)
        for left, right in (("p0", "p1"), ("p0", "p2"), ("c0", "c1"), ("e0", "e1")):
            a, b = (self.capture[k]["packet"].copy() for k in (left, right))
            a.pop("decisions")
            b.pop("decisions")
            self.assertEqual(a, b)
            self.assertEqual(set(a), {"instructions", "task", "items"})
        for key, result in results.items():
            self.assertTrue(result["citations_match"])
            self.assertEqual(result["visible"], {"p1": ["batch-proof"], "c1": ["token-proof"]}.get(key, []))
            self.assertEqual(result["edits"], 2 if key in ("p0", "p2", "c0") else 0)
            self.assertEqual(result["correct"], 6 if key in ("p1", "c1") else 4)
        self.assertEqual(results["p0"]["corrections"], {"B": "proof", "E": "proof"})
        self.assertEqual(results["c0"]["corrections"], {"B": "visual", "E": "visual"})
        self.assertEqual(self.capture["p0"], self.capture["p2"])
        self.assertEqual(self.capture["e0"], self.capture["e1"])

    def test_scoring_detects_missing_labels_bad_citations_and_changed_inputs(self):
        trial = self.capture["p1"]
        del trial["reply"]["answers"]["C"]
        trial["reply"]["used"] = []
        score = study.score("packing", trial["packet"], trial["reply"])
        self.assertFalse(score["citations_match"])
        self.assertEqual(score["corrections"], {"C": "hold"})
        trial["packet"]["decisions"] = []
        with self.assertRaisesRegex(ValueError, "recorded input changed"):
            study.replay(["p1"], self.capture)
