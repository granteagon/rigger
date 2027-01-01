"""Interactive questions in a disposable Core installation, without client accounts."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class OwnerInputTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        skill = self.home / "installed skill"
        shutil.copytree(Path(__file__).resolve().parents[1] / "skills/rigger", skill)
        self.script = skill / "scripts/owner_input.py"

    def check(self, *args, expected):
        result = subprocess.run([sys.executable, "-I", "-B", self.script, *args],
                                cwd=self.home, env=dict(HOME=str(self.home), PATH=os.environ["PATH"]),
                                capture_output=True, text=True)
        self.assertFalse((self.home / ".rigger").exists())
        if expected is None:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), expected)

    def test_local_fix_and_optional_demo_are_separate(self):
        self.check("routine", expected="decide")
        self.check("optional", expected="defer")
        self.check("approval", "--independent", expected="continue")
        self.check("approval", expected="ask")

    def test_use_available_evidence_before_interrupting(self):
        self.check("fact", "--source", "--specialist", expected="check-source")
        self.check("choice", "--specialist", expected="consult")
        self.check("answered", expected="decide")
        self.check("fact", expected="ask")
        self.check("choice", expected="ask")

    def test_fresh_permission_cannot_be_delegated(self):
        self.check("approval", "--source", "--specialist", expected="ask")
        self.check("approval", "--independent", "--urgent", expected="ask")
        self.check("approval", "--pending", "--urgent", expected="wait")
        self.check("choice", "--pending", "--independent", expected="continue")

    def test_invalid_classification_never_returns_a_decision(self):
        self.check(expected=None)
        self.check("routine", "approval", expected=None)
        self.check("approval", "--approve", expected=None)
