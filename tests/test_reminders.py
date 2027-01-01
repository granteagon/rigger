"""Exercise per-client onboarding in a disposable personal installation."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(os.name == "posix", "personal reminders need POSIX")
class RemindersTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "user home"
        self.pkg = self.home / ".agents/skills/rigger"
        shutil.copytree(Path(__file__).resolve().parents[1] / "skills/rigger", self.pkg)
        self.claude = self.home / ".claude/skills/rigger"
        self.claude.parent.mkdir(parents=True)
        self.claude.symlink_to(self.pkg)
        self.settings = self.home / ".claude/settings.json"
        self.hooks = self.home / ".codex/hooks.json"
        self.hooks.parent.mkdir()
        self.state = self.home / ".rigger/activation"
        self.market = self.home / ".agents/plugins/marketplace.json"
        self.cache = self.home / ".codex/plugins/cache/rigger-local/rigger/local"
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.codex = self.bin / "codex"
        self.codex.write_text(f"""#!{sys.executable}
import json, os, sys, shutil
from pathlib import Path
assert sys.argv[1:] == ["plugin", "add", "rigger@rigger-local", "--json"]
home = Path.home()
market = json.loads((home / ".agents/plugins/marketplace.json").read_bytes())
dest = home / ".codex/plugins/cache/rigger-local/rigger/local"
entry, = [item for item in market["plugins"] if item["name"] == "rigger"]
shutil.copytree(home / entry["source"]["path"], dest)
print(json.dumps(dict(pluginId="rigger@rigger-local", installedPath=str(dest))))
""")
        self.codex.chmod(0o700)

    def cli(self, *args, fail=False, env=None):
        result = subprocess.run(
            [sys.executable, "-IB", self.pkg / "scripts/reminders.py", *args],
            env={"HOME": str(self.home), "PATH": str(self.bin) + os.pathsep + os.environ["PATH"], **(env or {})},
            cwd=self.home, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, not fail, result.stderr)
        if not fail:
            return json.loads(result.stdout)

    def upgrade(self):
        info = self.pkg / "core.json"
        data = json.loads(info.read_bytes())
        data["version"] = "9.0.1"
        info.write_text(json.dumps(data))

    def test_personal_link_and_independent_choices(self):
        prior = {"other": 1, "hooks": {"UserPromptSubmit": [
            {"hooks": [{"type": "command", "command": "other"}]}]}}
        self.hooks.write_text(json.dumps(prior))
        result = self.cli("offer")
        self.assertEqual(set(result), {"codex", "claude"})
        self.assertEqual(result["codex"]["file"], str(self.hooks))
        self.assertEqual(result["claude"]["file"], str(self.settings))
        self.assertIn(str(self.claude), result["claude"]["group"]["hooks"][0]["command"])
        self.assertEqual(json.loads(self.hooks.read_text()), prior)
        self.assertFalse(self.settings.exists())
        self.assertEqual(self.cli("offer"), {})
        self.cli("decline", "claude")
        token = result["codex"]["approval"]
        self.assertEqual(self.cli("connect", "codex", token)["status"], "configured")
        self.assertTrue((self.cache / ".codex-plugin/plugin.json").is_file())
        self.assertIn("Rigger", result["codex"]["group"]["hooks"][0]["statusMessage"])
        self.assertEqual(json.loads(self.hooks.read_text()), prior)
        self.upgrade()
        self.assertEqual(self.cli("offer"), {})
        self.assertFalse(self.settings.exists())
        self.assertNotIn("approval", self.cli("preview", "codex"))
        retry = self.cli("preview", "claude")
        self.cli("connect", "claude", retry["approval"])
        self.assertIn("hook claude", self.settings.read_text())
        self.assertEqual(json.loads(self.hooks.read_text()), prior)

    def test_configured_does_not_claim_delivery_or_trust(self):
        for client, prefix in (("codex", "$rigger"), ("claude", "/rigger")):
            proposal = self.cli("preview", client)
            connected = self.cli("connect", client, proposal["approval"])
            existing = self.cli("preview", client)
            for result in ([connected] if client == "codex" else [connected, existing]):
                self.assertEqual(result["status"], "configured")
                self.assertIn("unverified", result["verify"])
                self.assertIn(prefix + " activation probe", result["verify"])
                self.assertEqual("/hooks" in result["verify"], client == "codex")

    def test_local_plugin_prevents_duplicate_user_config_even_after_preview(self):
        proposal = self.cli("preview", "codex")
        source = self.pkg / "codex-plugin"
        manifest = json.loads((source / "plugin.json").read_text())
        self.assertEqual(manifest["interface"]["displayName"], "Rigger")
        hook, = json.loads((source / manifest["hooks"]).read_text())["hooks"]["UserPromptSubmit"]
        command, = hook["hooks"]
        self.assertIn("Rigger", command["statusMessage"])
        self.assertIn("activation.py", command["command"])
        dest = self.hooks.parent / "plugins/cache/rigger-local/rigger" / manifest["version"]
        shutil.copytree(source, dest)
        item = self.cli("preview", "codex")
        self.assertEqual(item["status"], "review")
        self.assertIn("Rigger", item["reason"])
        self.assertNotIn("approval", item)
        self.cli("connect", "codex", proposal["approval"], fail=True)
        self.assertFalse(self.hooks.exists())
        self.assertEqual(self.cli("offer")["codex"]["status"], "review")

    def test_legacy_hook_migration_and_catalog_preservation(self):
        old = json.loads(subprocess.check_output(
            [sys.executable, "-IB", self.pkg / "scripts/activation.py", "config", "codex"]))
        other = {"hooks": [{"type": "command", "command": "another"}]}
        old["hooks"]["UserPromptSubmit"].append(other)
        self.hooks.write_text(json.dumps(old))
        self.market.parent.mkdir()
        entry = {"name": "other", "source": {"source": "local", "path": "./plugins/other"}}
        self.market.write_text(json.dumps({"name": "mine", "plugins": [entry]}))
        plan = self.cli("offer")["codex"]
        self.assertIn("remove", plan)
        self.assertEqual(json.loads(self.hooks.read_text()), old)
        self.assertFalse(self.cache.exists())
        self.market.write_text(self.market.read_text() + " ")
        self.cli("connect", "codex", plan["approval"], fail=True)
        self.assertEqual(json.loads(self.hooks.read_text()), old)
        self.assertEqual(len(json.loads(self.market.read_text())["plugins"]), 1)
        plan = self.cli("preview", "codex")
        self.assertIn("rigger@mine", plan["install"])
        self.codex.write_text(self.codex.read_text().replace("rigger@rigger-local", "rigger@mine")
                             .replace("cache/rigger-local", "cache/mine"))
        self.assertEqual(self.cli("connect", "codex", self.cli("preview", "codex")["approval"])["status"], "configured")
        self.assertEqual(json.loads(self.hooks.read_text())["hooks"]["UserPromptSubmit"], [other])
        market = json.loads(self.market.read_text())
        self.assertEqual(market["plugins"][0], entry)
        self.assertEqual(len(market["plugins"]), 2)
        self.assertNotIn("approval", self.cli("preview", "codex"))

    def test_plugin_source_conflict_or_change_never_installs(self):
        proposal = self.cli("preview", "codex")
        mark = self.pkg / "codex-plugin/assets/mark.svg"
        mark.write_text("changed")
        self.cli("connect", "codex", proposal["approval"], fail=True)
        self.assertFalse(self.market.exists() or self.cache.exists())
        self.market.parent.mkdir()
        self.market.write_text(json.dumps({"name": "other", "plugins": [
            {"name": "rigger", "source": {"source": "local", "path": "./other"}}]}))
        self.assertEqual(self.cli("preview", "codex")["status"], "review")
        self.assertFalse(self.hooks.exists() or self.cache.exists())

    def test_untrusted_catalog_and_project_cli_leave_settings_alone(self):
        proposal = self.cli("preview", "codex")
        self.market.parent.symlink_to(self.bin)
        self.cli("connect", "codex", proposal["approval"], fail=True)
        self.market.parent.unlink()
        (self.bin / ".git").mkdir()
        self.cli("connect", "codex", proposal["approval"], fail=True)
        self.assertFalse(self.market.exists() or self.cache.exists())

    def test_cursor_decline_survives_update_and_does_not_change_legacy_preferences(self):
        (self.home / ".cursor").mkdir()
        self.cli("offer")
        prior = (self.state / "reminders.json").read_bytes()
        self.cli("decline", "cursor")
        self.assertEqual(prior, (self.state / "reminders.json").read_bytes())
        self.upgrade()
        self.assertEqual(set(self.cli("offer")), {"claude", "codex"})

    def test_failed_plugin_install_keeps_user_hook(self):
        old = subprocess.check_output(
            [sys.executable, "-IB", self.pkg / "scripts/activation.py", "config", "codex"])
        self.hooks.write_bytes(old)
        self.codex.write_text("#!/bin/sh\nexit 1\n")
        plan = self.cli("preview", "codex")
        self.assertEqual(self.cli("connect", "codex", plan["approval"])["status"], "review")
        self.assertEqual(self.hooks.read_bytes(), old)
        self.assertFalse(self.market.exists())

    def test_cursor_offer_bound_to_session_start_and_single_root(self):
        hooks = self.home / ".cursor/hooks.json"
        hooks.parent.mkdir()
        prior = {"version": 1, "hooks": {"stop": [{"command": "other"}]}}
        hooks.write_text(json.dumps(prior))
        item = self.cli("offer")["cursor"]
        self.assertEqual(json.loads(hooks.read_text()), prior)
        self.assertEqual(item["event"], "sessionStart")
        self.cli("connect", "cursor", item["approval"])
        data = json.loads(hooks.read_text())
        self.assertEqual(data["hooks"]["stop"], prior["hooks"]["stop"])
        command, = data["hooks"]["sessionStart"]
        self.assertEqual(command["timeout"], 5)
        self.assertEqual(self.cli("preview", "cursor")["status"], "configured")
        env = dict(HOME=str(self.home), PATH=os.environ["PATH"])
        subprocess.check_output([sys.executable, "-IB", self.pkg / "scripts/activation.py",
                                 "set", "project"], env=env, cwd=self.home)
        output = subprocess.check_output(command["command"], shell=True, env=env,
            input=json.dumps(dict(hook_event_name="sessionStart", workspace_roots=[str(self.home)])),
            text=True, cwd=self.home)
        self.assertIn("Project mode", json.loads(output)["additional_context"])

    def test_concurrent_first_use_and_update_after_deferral(self):
        with ThreadPoolExecutor(3) as pool:
            results = list(pool.map(self.cli, ["offer"] * 3))
        self.assertEqual(sum("codex" in r for r in results), 1)
        self.assertEqual(sum("claude" in r for r in results), 1)
        self.upgrade()
        self.assertEqual(set(self.cli("offer")), {"codex", "claude"})
        self.assertFalse(self.settings.exists() or self.hooks.exists())

    def test_project_and_absent_client(self):
        self.claude.unlink()
        self.assertEqual(set(self.cli("offer")), {"codex"})
        dest = self.home / "project/.agents/skills/rigger"
        shutil.copytree(self.pkg, dest)
        self.pkg = dest
        self.upgrade()
        self.assertEqual(self.cli("offer"), {})
        self.cli("preview", "codex", fail=True)

    def test_no_merge_on_change_duplicate_or_link(self):
        token = self.cli("preview", "codex")["approval"]
        self.hooks.write_text('{"other":2}')
        self.cli("connect", "codex", token, fail=True)
        self.assertEqual(self.hooks.read_text(), '{"other":2}')
        self.hooks.unlink()
        self.hooks.symlink_to(self.settings)
        self.cli("connect", "codex", token, fail=True)
        self.assertFalse(self.settings.exists())
        self.hooks.unlink()
        for bad in ['{"hooks":null}', '{"hooks":{},"hooks":{}}', '{',
                    '{"hooks":{"UserPromptSubmit":[{"hooks":[{"command":"old/rigger/scripts/activation.py hook codex"}]}]}}']:
            self.hooks.write_text(bad)
            self.cli("preview", "codex", fail=True)
            self.assertEqual(self.hooks.read_text(), bad)
        self.assertIn("claude", self.cli("offer"))

    def test_private_preferences_and_custom_home(self):
        self.claude.unlink()
        env = {"CODEX_HOME":str(self.home / "alternate")}
        path = Path(self.cli("preview", "codex", env=env)["file"])
        self.assertEqual(path, self.home / "alternate/hooks.json")
        self.assertFalse(self.state.exists())
        self.state.mkdir(parents=True, mode=0o700)
        self.state.parent.chmod(0o700)
        target = self.home / "unrelated"
        (self.state / "reminders.json").symlink_to(target)
        self.cli("decline", "codex", fail=True)
        self.assertFalse(target.exists())
        self.assertFalse(path.exists())

    def test_stale_approval_after_refusal_or_upgrade(self):
        first = self.cli("offer")["codex"]["approval"]
        self.cli("decline", "codex")
        self.cli("connect", "codex", first, fail=True)
        newer = self.cli("preview", "codex")["approval"]
        self.upgrade()
        self.cli("connect", "codex", newer, fail=True)
        self.assertFalse(self.hooks.exists())
        self.assertNotIn("codex", self.cli("offer"))

    def test_reject_project_settings_and_unsafe_install(self):
        project = self.home / "checkout"
        (project / ".git").mkdir(parents=True)
        self.cli("preview", "codex", env={"CODEX_HOME":str(project / ".codex")}, fail=True)
        token = self.cli("preview", "codex")["approval"]
        script = self.pkg / "scripts/activation.py"
        script.chmod(0o666)
        self.cli("connect", "codex", token, fail=True)
        self.assertFalse(self.hooks.exists())

    def test_no_changes_for_invalid_group(self):
        raw = '{"hooks":{"UserPromptSubmit":[{"hooks":[{}]}]}}'
        self.hooks.write_text(raw)
        self.cli("preview", "codex", fail=True)
        self.assertEqual(self.hooks.read_text(), raw)

    def test_actual_update_preview_failure_success_and_recovery(self):
        # Exercise a stable-to-stable switch even on a development branch.
        self.upgrade()
        # Use the installed updater, substituting only the release service.
        code = """
import json, sys
from pathlib import Path
root = Path.cwd()/'.agents/skills/rigger'
sys.path.insert(0,str(root/'scripts'))
import releases as r, maintenance
old = r.package_files(root)
new = {**old, 'core.json':json.dumps({**r.manifest(old['core.json']), 'version':'9.1.0'}).encode()}
r.latest = lambda: '9.1.0'
r.release = lambda version: ('a'*40,new) if version=='9.1.0' else ('b'*40,old)
maintenance.main(root)
"""
        def call(*args, ok=True):
            result = subprocess.run([sys.executable, "-IB", "-c", code, *args],
                                    env=dict(HOME=str(self.home), PATH=str(self.bin) + os.pathsep + os.environ["PATH"]),
                                    cwd=self.home, text=True, capture_output=True)
            self.assertEqual(result.returncode == 0, ok, result.stderr)
            return result.stdout
        self.assertNotIn("reminders", call("update"))
        self.assertNotIn("reminders", call("update", "--apply", "c"*40, ok=False))
        self.assertFalse(self.state.exists())
        result = call("update", "--apply", "a"*40)
        self.assertIn("Installed Core 9.1.0", result)
        self.assertEqual(set(json.loads(result.split("Optional prompt reminders: ")[1])),
                         {"claude", "codex"})
        self.assertEqual(self.cli("offer"), {})
        self.assertNotIn("reminders", call("update"))
        self.assertNotIn("reminders", call("rollback"))
        (self.state / "reminders.json").write_text("null")
        result = call("update", "--apply", "a"*40)
        self.assertIn("Prompt reminder setup unavailable", result)
        self.assertEqual(json.loads((self.pkg / "core.json").read_text())["version"], "9.1.0")
        self.assertFalse(self.hooks.exists() or self.settings.exists())
