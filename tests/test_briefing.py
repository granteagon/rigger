"""Run installed reports under real private Git scopes with no provider or timer."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
from test_workspace import WorkspaceCase


class Briefings(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.root, _ = self.repo("project")
        self.day = "2026-12-31"
        self.packet = dict(priority="Review the fix", blocked="Waiting for test",
                           available="Prepare inputs", questions="No verified questions", evidence=["issue 5"])

    def briefing(self, *args, **kw):
        kw.setdefault("cwd", self.root)
        return self.call(*args, script="briefing", **kw)

    def test_scope_retry_and_pause(self):
        for verb in ("preview", "status"):
            self.assertFalse(self.briefing(verb)["configured"])
        self.briefing("finish", self.day, data=self.packet, ok=False)
        self.assertFalse((self.home / ".rigger").exists())
        args = ("run", self.day, "--slot", "morning")
        with ThreadPoolExecutor(2) as pool:
            first, second = pool.map(lambda _: self.briefing(*args), range(2))
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "pending")
        self.briefing("finish", *args[1:], data=dict(self.packet, evidence=[]), ok=False)
        self.assertTrue(self.briefing("pause")["paused"])
        self.assertEqual(self.briefing("run", self.day)["status"], "held")
        self.assertFalse(self.briefing("resume")["paused"])
        done = self.briefing("finish", *args[1:], data=self.packet)
        self.assertEqual(done["report"], self.packet)
        self.assertEqual(done["run"], first["run"])
        self.briefing("finish", *args[1:], data=dict(self.packet, priority="Different"), ok=False)
        linked = self.home / "linked"
        subprocess.run(["git", "worktree", "add", "-qd", linked], cwd=self.root, check=True, env=self.env)
        self.assertEqual(self.briefing(*args, cwd=linked), done)
        self.assertNotEqual(self.briefing("run", self.day, "--slot", "evening")["run"], first["run"])
        self.assertFalse(self.briefing("status", cwd=self.repo("other")[0])["configured"])
        self.assertFalse(subprocess.check_output(["git", "status", "--porcelain"], cwd=self.root, env=self.env))

    def test_ways_and_recovery(self):
        self.briefing("run", "bad-date", ok=False)
        args = (self.day, "--routine", "ways")
        run = self.briefing("run", *args)["run"]
        self.briefing("finish", *args, data=self.packet, ok=False)
        packet = dict(problem="Outcome unknown", cause="Missing proof", options="Wait or check",
                      collaboration="Two handoffs", proposal="Ask for a receipt", evidence=["review 5"])
        done = self.briefing("finish", *args, data=packet)
        self.assertEqual(done["report"], packet)
        space, key = run.split("/")
        path = self.home / ".rigger/workspaces" / space / "runs" / key
        (path / "00000004.json").unlink()
        self.assertEqual(self.briefing("run", *args)["status"], "pending")
        self.assertEqual(self.briefing("finish", *args, data=packet), done)
        self.assertFalse(self.briefing("status")["configured"])
