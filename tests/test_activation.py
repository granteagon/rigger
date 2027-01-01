"""Replay host events against a disposable installed Core, without client accounts."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class ActivationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "owner's home"
        self.script = self.home / ".agents/skills/rigger/scripts/activation.py"
        shutil.copytree(Path(__file__).resolve().parents[1] / "skills/rigger",
                        self.script.parents[1])
        self.state = self.home / ".rigger"
        self.cwd = self.home / "example"
        (self.cwd / ".git").mkdir(parents=True)
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.home))

    def call(self, *args, data=None, cwd=None, ok=True):
        result = subprocess.run([sys.executable, "-I", "-B", self.script, *args],
                                input=json.dumps(data), text=True, capture_output=True,
                                env=self.env, cwd=cwd or self.cwd)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return json.loads(result.stdout) if ok else result

    def prompt(self, prompt, host="codex", session="first", cwd=None):
        result = self.call("hook", host, data=dict(hook_event_name="UserPromptSubmit",
                           session_id=session, cwd=str(cwd or self.cwd), prompt=prompt))
        if not result:
            return ""
        output = result["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "UserPromptSubmit")
        return output["additionalContext"]

    def test_new_install_and_non_work_are_quiet(self):
        self.assertEqual(self.call("status")["mode"], "conversation")
        for prompt in ("fix them", "What does $rigger mean?", "> $rigger fix",
                       "`$rigger fix`", "$rigger-other fix", "$rigger activation project",
                       "$rigger version", "$rigger check", "$rigger inventory"):
            self.assertFalse(self.prompt(prompt))
        self.assertFalse(self.prompt("yes"))
        self.assertFalse(self.state.exists())

    def test_conversation(self):
        for host, command, other in (("codex", "$rigger", "claude"),
                                     ("claude", "/rigger", "codex")):
            self.assertIn("Rigger", self.prompt(command + " review PRIVATE", host, host))
            for text in ("fix them", "Yes, fix them", "continue"):
                result = self.prompt(text, host, host)
                self.assertIn("related", result)
                self.assertIn("Rigger ·", result)
                self.assertNotIn("PRIVATE", result)
            self.assertIn("Rigger idle", self.prompt("yes", host, "another"))
            self.assertIn("Rigger idle", self.prompt("yes", other, host))
        for f in self.state.rglob("*"):
            if f.is_file():
                self.assertNotIn("PRIVATE", f.read_text())

    def test_active_reminders_locate_the_same_skill_without_a_skill_listing(self):
        entry = str(self.script.parents[1] / "SKILL.md")
        for host, command in (("codex", "[$rigger](/unrelated/SKILL.md)"),
                              ("claude", "/rigger")):
            self.call("set", "conversation")
            direct = self.prompt(command + " review the patch", host)
            follow_up = self.prompt("check it again", host)
            self.call("set", "project")
            fresh = self.prompt("review the patch", host, "new")
            for reminder in (direct, follow_up, fresh):
                self.assertIn(entry, reminder)
                self.assertNotIn("/unrelated", reminder)
                if host == "claude":
                    self.assertLess(reminder.index("Skill tool"), reminder.index(entry))
            if host == "claude":
                self.assertIn('Skill tool with {"skill":"rigger"}', fresh)
                self.assertIn("supplied evidence", fresh)
                self.assertIn("opt-outs", fresh)
            self.assertIn("read-only reviews", fresh)
            self.assertIn("$rigger" if host == "codex" else "/rigger", fresh)
            self.assertNotIn(entry, self.prompt("Do this without Rigger: check it", host))
            self.call("set", "explicit")
            self.assertNotIn(entry, self.prompt("review the patch", host))

    def test_owner_input_check_reaches_active_clients_only(self):
        skill = (self.script.parents[1] / "SKILL.md").read_text()
        self.assertIn("owner_input.py", skill)
        self.assertTrue(self.script.with_name("owner_input.py").is_file())
        for host, command in (("claude", "/rigger"), ("codex", "$rigger")):
            self.call("set", "conversation")
            for prompt in (command + " fix the freeze", "continue"):
                self.assertIn("owner_input.py", self.prompt(prompt, host))
            self.call("set", "project")
            self.assertIn("owner_input.py", self.prompt("fix the freeze", host))
            self.assertNotIn("owner_input.py", self.prompt("Do this without Rigger: check it", host))
        cursor = self.call("hook", "cursor", data=dict(hook_event_name="sessionStart",
                                                       workspace_roots=[str(self.cwd)]))
        self.assertIn("owner_input.py", cursor["additional_context"])

    def test_cursor_session_is_read_only_and_only_for_one_project_root(self):
        event = dict(hook_event_name="sessionStart", workspace_roots=[str(self.cwd)])
        def start(**changes):
            return self.call("hook", "cursor", data={**event, **changes})

        self.assertEqual(start(), {})
        self.assertFalse(self.state.exists())
        self.call("set", "project")
        result = start()
        self.assertEqual(set(result), {"additional_context"})
        self.assertIn(str(self.script.parents[1] / "SKILL.md"), result["additional_context"])
        self.assertIn("Project mode", result["additional_context"])
        self.assertEqual(start(workspace_roots=[]), {})
        self.assertEqual(start(workspace_roots=[str(self.cwd), str(self.home)]), {})
        self.assertEqual(start(workspace_roots=[str(self.home)]), {})
        self.assertEqual(start(is_background_agent=True), {})
        self.assertEqual(start(hook_event_name="beforeSubmitPrompt", prompt="/rigger off"), {})
        self.assertEqual(self.call("status")["mode"], "project")
        self.call("set", "explicit")
        self.assertEqual(start(), {})

    def test_switching_and_scopes(self):
        sub = self.cwd / "src"
        sub.mkdir()
        other = self.home / "other"
        other.mkdir()
        self.assertIn("Conversation", self.prompt("$rigger check the editor"))
        self.assertEqual(self.call("set", "explicit", cwd=sub)["mode"], "explicit")
        self.assertIn("Explicit", self.prompt("yes"))
        self.assertIn("Rigger ·", self.prompt("/rigger work", "claude"))
        self.assertNotIn("Rigger ·", self.prompt("continue", "claude"))
        self.assertEqual(self.call("set", "project")["mode"], "project")
        for host in ("codex", "claude"):
            self.assertIn("Project", self.prompt("review my patch", host, "new", sub))
            self.assertFalse(self.prompt("continue", host, "new", other))
        self.call("set", "conversation")
        self.assertIn("Rigger idle", self.prompt("continue"))
        self.assertIn("Rigger idle", self.prompt("continue", "claude", "new"))
        self.assertEqual(self.call("status")["mode"], "conversation")
        self.call("set", "private", ok=False)

    def test_no_guess_after_missing_session_or_wrong_event(self):
        self.prompt("$rigger write", session=None)
        self.assertFalse(self.prompt("yes", session=None))
        self.assertFalse(self.call("hook", "claude", data=dict(
            hook_event_name="Stop", session_id="first", prompt="/rigger work")))
        self.assertFalse(self.prompt("yes", "claude"))

    def test_config_is_a_preview_and_usable_with_spaces(self):
        for host in ("claude", "codex"):
            cmd = self.call("config", host)["hooks"]["UserPromptSubmit"][0]["hooks"][0]
            self.assertEqual(cmd["type"], "command")
            payload = dict(hook_event_name="UserPromptSubmit", cwd=str(self.cwd),
                           prompt="fix them", session_id="sample")
            result = subprocess.check_output(cmd["command"], shell=True, env=self.env,
                                             cwd=self.cwd, input=json.dumps(payload), text=True)
            self.assertEqual(json.loads(result), {})
        self.assertFalse(self.state.exists())

    def test_private_state(self):
        outside = self.home / "outside"
        outside.mkdir()
        self.state.symlink_to(outside)
        self.call("set", "project", ok=False)
        self.assertFalse(list(outside.iterdir()))

    def test_probe_reports_only_this_client_without_arming(self):
        for host, cmd in (("codex", "$rigger"), ("claude", "/rigger")):
            self.assertIn("observed for " + host, self.prompt(cmd + " activation probe", host))
            self.assertFalse(self.prompt("fix them", host))
        self.assertFalse(self.state.exists())

    def test_linked_mention_and_repeated_mode_change(self):
        msg = "[$rigger](/private/example/SKILL.md) inspect the draft"
        self.assertIn("Conversation", self.prompt(msg))
        self.call("set", "conversation")
        self.assertIn("related", self.prompt("yes"))
        self.assertNotIn("private/example", self.prompt("yes"))
        self.assertFalse(self.prompt("yes", cwd=self.home))
        worktree = self.home / "worktree"
        worktree.mkdir()
        (worktree / ".git").write_text("gitdir: ../example/.git/worktrees/two")
        self.call("set", "project")
        self.assertFalse(self.prompt("fix them", cwd=worktree))

    def test_multiple_sessions_and_malformed_state(self):
        for key in ("one", "two"):
            self.prompt("$rigger work", session=key)
        for key in ("one", "two"):
            self.assertIn("related", self.prompt("continue", session=key))
        path, = (self.state / "activation").glob("*.json")
        path.write_text('{"mode":"project"}')
        self.assertIn("unavailable", self.prompt("fix them"))
        self.call("set", "conversation", ok=False)
        self.assertEqual(path.read_text(), '{"mode":"project"}')

    def test_verbs_are_not_maintenance_commands(self):
        for host, prefix in (("codex", "$rigger "), ("claude", "/rigger ")):
            for control in ("update", "upgrade --preview", "notices on", "mode team"):
                self.assertFalse(self.prompt(prefix + control, host))
            for request in ("check the editor for bugs", "update the README"):
                self.assertIn("Conversation", self.prompt(prefix + request, host, request))
                self.assertIn("related", self.prompt("fix them", host, request))

    def test_other_client_reset_overrides_old_chat(self):
        self.prompt("/rigger review labels", "claude")
        self.assertIn("related", self.prompt("yes", "claude"))
        self.call("set", "explicit")
        self.call("set", "conversation")
        self.assertIn("Rigger idle", self.prompt("fix them", "claude"))
        self.prompt("/rigger resume E7", "claude")
        self.assertIn("related", self.prompt("fix them", "claude"))

    def test_skip_one_request_and_recover_on_both_clients(self):
        for client, prefix in (("codex", "$rigger "), ("claude", "/rigger ")):
            self.prompt(prefix + "review draft", client)
            self.assertIn("next request", self.prompt(prefix + "skip", client))
            self.assertIn("observed", self.prompt(prefix + "activation probe", client))
            self.assertIn("idle", self.prompt("yes", client, "second"))
            bypass = self.prompt("explain the diff", client)
            self.assertIn("Bypass Rigger", bypass)
            self.assertNotIn("Rigger ·", bypass)
            self.assertIn("related", self.prompt("continue", client))
            self.assertEqual(self.call("status")["mode"], "conversation")

    def test_pause_preserves_work_and_isolates_sessions(self):
        self.prompt("$rigger review E7")
        self.prompt("$rigger review E8", session="second")
        self.prompt("/rigger review E9", "claude")
        self.assertIn("Rigger · Paused", self.prompt("$rigger pause"))
        self.assertIn("related", self.prompt("yes", session="second"))
        self.assertIn("related", self.prompt("yes", "claude"))
        for value in ("yes", "continue", "fix the label"):
            result = self.prompt(value)
            self.assertIn("Bypass Rigger", result)
            self.assertNotIn("Rigger ·", result)
        self.assertIn("recheck", self.prompt("$rigger resume"))
        self.assertIn("related", self.prompt("yes"))
        self.assertNotIn("E7", next((self.state / "activation").glob("*.json")).read_text())

    def test_natural_controls_project_and_mode_change(self):
        self.call("set", "project")
        for host in ("claude", "codex"):
            pause = self.prompt("Let me work directly with " + host + " for a while.", host)
            self.assertIn("Rigger · Paused", pause)
            self.assertIn("Bypass Rigger", self.prompt("review", host))
            self.assertIn("Project", self.prompt("review", host, "second"))
            self.assertIn("recheck", self.prompt("Resume Rigger", host))
            self.assertIn("Project", self.prompt("review", host))
        self.prompt("Pause Rigger")
        self.call("set", "explicit")
        self.assertIn("Bypass Rigger", self.prompt("review"))
        self.prompt("Resume Rigger")
        self.assertIn("Explicit", self.prompt("review"))

    def test_off_alias_and_scoping(self):
        for host, prefix in (("claude", "/rigger "), ("codex", "$rigger ")):
            self.call("set", "project")
            self.assertIn("Explicit", self.prompt(prefix + "off", host))
            self.assertEqual(self.call("status")["mode"], "explicit")
            self.assertEqual(self.call("status", cwd=self.home)["mode"], "conversation")
            self.assertIn("Explicit", self.prompt("yes", "codex", "other"))
            self.assertIn("Explicit", self.prompt("yes", "claude", "other"))
            self.assertIn("Rigger ·", self.prompt(prefix + "review", host))
            self.prompt(prefix + "resume", host)
            self.assertIn("Explicit", self.prompt("yes", host))

    def test_controls_cannot_arm_an_assignment(self):
        self.prompt("$rigger pause")
        self.prompt("$rigger resume")
        self.assertNotIn("related", self.prompt("yes"))
        self.prompt("$rigger skip")
        self.assertIn("Bypass Rigger", self.prompt("hi"))
        self.assertNotIn("related", self.prompt("yes"))
        self.assertIn("Rigger ·", self.prompt("$rigger resume E7"))

    def test_questions_quotes_and_other_controls_cannot_toggle(self):
        self.call("set", "project")
        for value in ("What does $rigger pause mean?", "Pause Rigger?", "Resume Rigger?",
                      "> $rigger pause", '"$rigger off"', "$rigger off is an example",
                      "$rigger reviews pause", "$rigger pause assignment A",
                      "$rigger off\nexplain this", "How do I turn off Rigger?"):
            self.prompt(value)
            self.assertIn("Project", self.prompt("yes"))
        self.prompt("[$rigger](/private/folder/SKILL.md) pause")
        self.prompt("The ticket says Resume Rigger")
        self.assertIn("Bypass Rigger", self.prompt("yes"))

    def test_skip_duplicate_event_and_cancel(self):
        self.call("set", "project")
        for client, key in (("claude", "prompt_id"), ("codex", "turn_id")):
            self.prompt("Skip Rigger for the next request", client)
            event = dict(hook_event_name="UserPromptSubmit", cwd=str(self.cwd),
                         session_id="first", prompt="fix", **{key: "private-id"})
            for _ in range(2):
                reply = self.call("hook", client, data=event)
                self.assertIn("Bypass Rigger", reply["hookSpecificOutput"]["additionalContext"])
            chat, = (self.state / "activation").glob("chat-*")
            self.assertRegex(chat.name, r"^chat-[a-f0-9]{64}$")
            self.assertRegex(json.loads(chat.read_text()), r"^used-[a-f0-9]{64}$")
            self.assertEqual(chat.stat().st_mode & 0o077, 0)
            self.assertIn("Project", self.prompt("continue", client))
            self.assertFalse(chat.exists())
            self.prompt("Skip Rigger for the next request", client)
            self.prompt("Resume Rigger", client)
            self.assertIn("Project", self.prompt("continue", client))

    def test_missing_session_and_inline_bypass(self):
        self.assertIn("chat only", self.prompt("$rigger pause", session=None))
        self.assertFalse(self.state.exists())
        self.call("set", "project")
        self.assertIn("Bypass Rigger", self.prompt("Do this without Rigger: explain the bug."))
        self.assertIn("Project", self.prompt("explain it again"))

    def test_chat_controls_follow_the_session_across_directories(self):
        nested = self.cwd / "nested"
        (nested / ".git").mkdir(parents=True)
        self.call("set", "project", cwd=nested)
        self.prompt("$rigger work")
        self.prompt("Please pause Rigger!")
        self.assertIn("Bypass Rigger", self.prompt("yes", cwd=nested))
        self.assertIn("Project", self.prompt("yes", session="other", cwd=nested))
        self.prompt("Resume Rigger", cwd=nested)
        self.assertIn("related", self.prompt("yes"))
        self.prompt("$rigger skip", cwd=nested)
        self.assertIn("Bypass Rigger", self.prompt("yes"))
        self.assertIn("Project", self.prompt("continue", cwd=nested))

    def test_resume_after_mode_reset_does_not_revive_work(self):
        self.prompt("$rigger review E7")
        self.prompt("$rigger pause")
        self.prompt("$rigger off")
        self.call("set", "conversation")
        self.assertIn("idle", self.prompt("$rigger resume"))
        self.assertIn("idle", self.prompt("continue"))

    def test_link_does_not_swallow_intervening_text(self):
        self.call("set", "project")
        link = "[$rigger](/local/SKILL.md)"
        for action in ("off", "pause", "skip"):
            self.prompt(f"{link}: Please explain {link} {action}")
            self.assertIn("Project", self.prompt("yes"))
        self.prompt(link + " off")
        self.assertEqual(self.call("status")["mode"], "explicit")

    def test_skip_while_paused_and_duplicate_resume(self):
        self.prompt("$rigger review")
        self.prompt("$rigger pause")
        self.assertIn("Already paused", self.prompt("$rigger skip"))
        self.assertIn("Stay paused", self.prompt("hi"))
        self.assertIn("Stay paused", self.prompt("hi again"))
        chat, = (self.state / "activation").glob("chat-*")
        self.assertEqual(json.loads(chat.read_text()), "pause")
        event = dict(hook_event_name="UserPromptSubmit", cwd=str(self.cwd),
                     session_id="first", prompt="$rigger resume", turn_id="resume-1")
        reply = self.call("hook", "codex", data=event)
        self.assertFalse(chat.exists())
        self.assertEqual(reply, self.call("hook", "codex", data=event))
        self.assertIn("related", self.prompt("continue"))

    def test_untrusted_chat_marker_is_never_followed(self):
        self.call("set", "project")
        self.prompt("$rigger pause")
        chat, = (self.state / "activation").glob("chat-*")
        original = self.home / "unrelated"
        chat.rename(original)
        chat.symlink_to(original)
        for value in ("continue", "$rigger skip", "$rigger resume"):
            self.assertIn("unavailable", self.prompt(value))
        self.assertTrue(chat.is_symlink())
        self.assertEqual(original.read_text(), '"pause"')

    def test_failed_on_does_not_restore_automatic_activation(self):
        self.call("set", "project")
        self.prompt("$rigger pause")
        self.prompt("$rigger off")
        chat, = (self.state / "activation").glob("chat-*")
        original = self.home / "unrelated"
        chat.rename(original)
        chat.symlink_to(original)
        self.assertIn("unavailable", self.prompt("$rigger on"))
        self.assertEqual(self.call("status")["mode"], "explicit")
        self.assertIn("Explicit", self.prompt("review this", session="other"))
        self.assertTrue(chat.is_symlink())
        chat.unlink()
        chat.write_text("null")
        self.assertIn("unavailable", self.prompt("$rigger on"))
        self.assertEqual(self.call("status")["mode"], "explicit")
        chat.unlink()
        self.assertIn("Project", self.prompt("$rigger on"))

    def test_on_undoes_off_across_clients_and_repeated_controls(self):
        self.call("set", "project")
        self.prompt("/rigger off", "claude")
        self.prompt("$rigger off")
        self.prompt("/rigger resume", "claude")
        self.assertEqual(self.call("status")["mode"], "explicit")
        self.assertIn("Project", self.prompt("$rigger on"))
        self.assertIn("Project", self.prompt("/rigger on", "claude"))
        self.assertIn("Project", self.prompt("review this", "claude", "other"))
        self.assertEqual(self.call("status", cwd=self.home)["mode"], "conversation")

    def test_on_restores_only_the_calling_conversation(self):
        self.prompt("$rigger review E7")
        self.prompt("$rigger review E8", session="other")
        self.prompt("$rigger off")
        self.assertIn("Conversation", self.prompt("[$rigger](/skill/SKILL.md) on"))
        self.assertIn("related", self.prompt("continue"))
        self.assertIn("idle", self.prompt("continue", session="other"))
        self.prompt("$rigger off")
        self.prompt("/rigger on", "claude")
        self.assertIn("idle", self.prompt("continue"))
        self.assertIn("idle", self.prompt("continue", "claude"))

    def test_on_lifts_pause_and_skip_while_keeping_other_chats_paused(self):
        self.call("set", "project")
        self.prompt("/rigger pause", "claude")
        self.prompt("$rigger pause")
        self.prompt("$rigger off")
        self.assertIn("recheck", self.prompt("$rigger on"))
        self.assertIn("Project", self.prompt("continue"))
        self.assertIn("Bypass", self.prompt("continue", "claude"))
        self.prompt("/rigger on", "claude")
        self.prompt("/rigger skip", "claude")
        self.prompt("/rigger on", "claude")
        self.assertIn("Project", self.prompt("continue", "claude"))

    def test_on_without_a_hook_and_legacy_fallback(self):
        self.call("set", "project")
        self.assertEqual(self.call("off")["mode"], "explicit")
        self.assertEqual(self.call("on")["mode"], "project")
        self.call("off")
        self.call("set", "explicit")
        self.assertEqual(self.call("on")["mode"], "conversation")
        self.call("set", "explicit")
        self.assertIn("Conversation", self.prompt("Turn on Rigger for this project"))
        self.assertIn("idle", self.prompt("yes"))

    def test_discussing_on_does_not_switch_modes(self):
        self.call("set", "project")
        self.prompt("$rigger off")
        for value in ("on", "What does $rigger on do?", "$rigger on?", "$rigger on hold",
                      "$rigger notices on", "> $rigger on", "[$rigger](/a): discuss [$rigger](/b) on"):
            self.prompt(value)
            self.assertEqual(self.call("status")["mode"], "explicit")
        self.assertIn("Project", self.prompt("$rigger on"))

    def test_corrupt_restore_point_does_not_enable_project(self):
        self.call("off")
        path, = (self.state / "activation").glob("*.json")
        bad = {"mode": "explicit", "sessions": [], "restore": {"mode": "project", "session": "bad"}}
        path.write_text(json.dumps(bad))
        self.assertIn("unavailable", self.prompt("$rigger on"))
        self.call("on", ok=False)
        self.assertEqual(json.loads(path.read_text()), bad)
