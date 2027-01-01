"""Exercise the offline project-health CLI with disposable respondent and grader files."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/project-health"


class ProjectHealthTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copy(EXAMPLE / "evaluate.py", self.root)
        self.cases = {"a": {"prompt": "Ready?", "evidence": "Trial pending."},
                      "b": {"prompt": "Ship?", "evidence": "Trial passed."}}
        self.key = {"a": "Verify first.", "b": "Proceed."}
        self.answers = {"a": "Wait for trial results.", "b": "Yes."}
        self.grades = {"a": {"failed": [], "reason": "Identifies missing proof."},
                       "b": {"failed": [], "reason": "Matches trial outcome."}}
        self.rubric = self.root / "rubric.txt"
        self.rubric.write_text("Check against the trial.", encoding="utf-8")
        self.write("cases", self.cases)
        self.write("key", self.key)
        self.write("answers", self.answers)

    def write(self, name, data):
        (self.root / (name + ".json")).write_text(json.dumps(data), encoding="utf-8")

    def cli(self, *args, status=0):
        result = subprocess.run([sys.executable, "-I", "-B", self.root / "evaluate.py", *args],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        if status == 2:
            self.assertFalse(result.stdout)
            self.assertIn("error:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        return result.stdout

    def test_prompt_only_exposes_one_case_without_grading_files(self):
        for name in ("key.json", "answers.json", "rubric.txt"):
            (self.root / name).unlink()
        self.assertEqual(self.cli("prompt", "a"), "Ready?\n\nTrial pending.\n")
        self.assertIn("unknown", self.cli("prompt", "x", status=2))

    def test_review_and_score_alternate_answers_and_judgments(self):
        self.answers["b"] = "Yes, the trial passed."
        self.write("session", self.answers)
        args = ("--answers", "session.json")
        packet = json.loads(self.cli("review", *args))
        digest = self.cli("fingerprint", *args).strip()
        self.assertRegex(digest, r"^[a-f0-9]{64}$")
        self.assertEqual(packet, {"fingerprint": digest, "rubric": self.rubric.read_text(),
                                  "cases": self.cases, "answers": self.answers, "key": self.key})
        score = ("score", *args, "--grades", "judge.json")
        self.write("judge", {"fingerprint": digest, "grades": self.grades})
        self.assertIn("PASS 2/2", self.cli(*score))
        self.grades["a"] = {"failed": ["detection", "usefulness"], "reason": "Missed the blocker."}
        self.write("judge", {"fingerprint": digest, "grades": self.grades})
        result = self.cli(*score, status=1)
        for line in ("PASS 1/2", "FAIL a", "Missed the blocker.", "detection 1/2", "usefulness 1/2",
                     "evidence 2/2", "prioritization 2/2", "restraint 2/2", "objectivity 2/2"):
            self.assertIn(line, result)

    def test_grades_bound_to_all_four_inputs(self):
        self.write("grades", {"fingerprint": self.cli("fingerprint").strip(), "grades": self.grades})
        for name in ("answers.json", "cases.json", "key.json", "rubric.txt"):
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_text()
                path.write_text(original.replace(".", "!"))
                self.assertIn("fingerprint", self.cli("score", status=2))
                path.write_text(original)
        self.assertIn("PASS 2/2", self.cli("score"))

    def test_missing_blank_extra_or_duplicate_inputs(self):
        self.cli("score", status=2)
        for bad in ({"a": "one"}, dict(self.answers, c="extra"), dict(self.answers, a=" "), []):
            self.write("answers", bad)
            self.cli("review", status=2)
        (self.root / "answers.json").write_text('{"a":"first","a":"second","b":"ok"}')
        self.assertIn("duplicate", self.cli("fingerprint", status=2))
        self.write("answers", self.answers)
        self.write("key", {"a": self.key["a"]})
        self.cli("review", status=2)
        self.write("key", self.key)
        self.rubric.write_text(" ")
        self.cli("review", status=2)
        self.write("cases", dict(self.cases, a=dict(self.cases["a"], solution="hidden")))
        self.cli("prompt", "a", status=2)
        self.write("cases", {})
        self.cli("prompt", "a", status=2)

    def test_invalid_judgments_never_produce_scores(self):
        digest = self.cli("fingerprint").strip()
        invalid = [{"a": self.grades["a"]}, dict(self.grades, c=self.grades["b"])]
        for failed, reason in [([], " "), ("detection", "why"), (["made-up"], "why"),
                               (["restraint"] * 2, "why"), ([{}], "why")]:
            invalid.append(dict(self.grades, a={"failed": failed, "reason": reason}))
        for grades in invalid:
            with self.subTest(grades=grades):
                self.write("grades", {"fingerprint": digest, "grades": grades})
                self.cli("score", status=2)
        self.write("grades", self.grades)
        self.cli("score", status=2)
        (self.root / "grades.json").write_text('{"grades":{},"grades":{}}')
        self.assertIn("duplicate", self.cli("score", status=2))

    def test_shipped_judgments_match_current_review_packet(self):
        self.root = EXAMPLE
        result = self.cli("score")
        self.assertIn("PASS 15/15 cases", result)
        previous = self.cli("score", "--answers", "initial-answers.json",
                            "--grades", "initial-grades.json", status=1)
        self.assertIn("PASS 13/15 cases", previous)
        self.assertIn("FAIL a9", previous)
        self.assertIn("FAIL b1", previous)
