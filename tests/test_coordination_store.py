"""Use a fresh interpreter and disposable home for every coordination request."""
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import sys

from test_workspace import WorkspaceCase


DRIVER = """
import json, sys
sys.path.insert(0, sys.argv[1])
import coordination_store as store
action, args, limits = json.load(sys.stdin)
for key, value in limits.items():
    setattr(store, key, value)
try:
    print(json.dumps(getattr(store, action)(*args)))
except (ValueError, OSError) as exc:
    sys.exit(str(exc))
"""


class CoordinationStoreTest(WorkspaceCase):
    def invoke(self, action, *args, **limits):
        return subprocess.run([sys.executable, "-I", "-B", "-c", DRIVER, str(self.pkg / "scripts")],
                              cwd=self.home, env=self.env, capture_output=True, text=True,
                              input=json.dumps([action, args, limits]))

    def store(self, action, *args, ok=True, **limits):
        result = self.invoke(action, *args, **limits)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        if ok:
            return json.loads(result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse(result.stdout)

    def setUp(self):
        super().setUp()
        self.base = self.home / ".rigger" / "coordination"

    def test_restart_isolation_and_concurrent_append(self):
        first = self.store("create", self.brief)
        self.assertRegex(first, "^c-[0-9a-f]{16}$")
        other = self.store("create", {"decision": "unrelated"})
        with ThreadPoolExecutor(2) as writers:
            results = list(writers.map(lambda n: self.invoke("append", first, 0, {"job": n}), [1, 2]))
        self.assertEqual(sorted(p.returncode for p in results), [0, 1])
        winner = 1 if not results[0].returncode else 2
        self.store("append", first, 0, {"job": "stale"}, ok=False)
        self.store("append", first, 2, {"job": "skip"}, ok=False)
        self.store("append", first, True, {"job": "bool"}, ok=False)
        self.store("append", first, 1, {"job": "résumé"})
        self.assertEqual(self.store("load", first), [self.brief, [{"job": winner}, {"job": "résumé"}]])
        self.assertEqual(self.store("load", other), [{"decision": "unrelated"}, []])
        for path in self.base.parent.rglob("*"):
            self.assertFalse(path.stat().st_mode & 0o077)

    def test_invalid_inputs_and_missing_runs_do_not_initialize(self):
        for bad in ("../escape", "c-1234", "c-" + "a" * 16, None):
            self.store("load", bad, ok=False)
        self.store("create", [], ok=False)
        self.store("create", {"huge": "a" * 524288}, ok=False)
        self.assertFalse(self.base.parent.exists())

    def test_changed_swapped_or_missing_checkpoints_hold_only_affected_run(self):
        first = self.store("create", self.brief)
        other = self.store("create", self.brief)
        for run in (first, other):
            self.store("append", run, 0, {"result": "hold"})
        self.store("append", first, 1, {"result": "ok"})
        path = self.base / first / "00000001.json"
        for damage in (path.read_bytes().replace(b"hold", b"pass"),
                       (self.base / other / path.name).read_bytes(), b"bad"):
            path.write_bytes(damage)
            self.store("load", first, ok=False)
            self.store("append", first, 2, {"result": "late"}, ok=False)
        path.unlink()
        self.store("load", first, ok=False)
        self.assertEqual(self.store("load", other), [self.brief, [{"result": "hold"}]])

    def test_private_paths_and_growth_guards(self):
        self.base.parent.symlink_to(self.home)
        self.store("create", self.brief, ok=False)
        self.base.parent.unlink()
        run = self.store("create", self.brief)
        self.store("append", run, 0, [], ok=False)
        self.store("append", run, 0, {"data": "ok"}, ok=False, EVENT_LIMIT=0)
        self.store("append", run, 0, {"data": "x" * 512}, ok=False, RUN_LIMIT=512)
        self.assertEqual(self.store("load", run), [self.brief, []])
        path = self.base / run / "00000000.json"
        path.chmod(0o644)
        self.store("load", run, ok=False)
        path.chmod(0o600)
        target = path.rename(self.home / "target")
        path.symlink_to(target)
        self.store("load", run, ok=False)
        self.store("append", run, 0, {"data": "ok"}, ok=False)
