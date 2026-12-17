import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/rigger/scripts"))
import releases as r


def package(version):
    files = {key: b"sample" for key in r.REQUIRED}
    files["SKILL.md"] = b"---\nname: rigger\n---\n"
    files["scripts/inspect_core.py"] = b"pass"
    files["core.json"] = json.dumps({"version": version, "factory_contract": 2, "changes": "New workflow tools"}).encode()
    return files


def install(root, files):
    for name, data in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def archive(files, sha):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.comment = sha.encode()
        for name, data in files.items():
            item = zipfile.ZipInfo(f"rigger-{sha}/skills/rigger/{name}")
            item.external_attr = 0o100644 << 16
            z.writestr(item, data)
    return buffer.getvalue()


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.root = self.home / "manual" / "rigger"
        self.cache = self.home / ".rigger/notices.json"
        env = patch.dict(os.environ, HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        install(self.root, package("0.1.0"))

    def check(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            code = r.check(self.root)
        return code, output.getvalue()

    def test_check_online_and_drift(self):
        with patch.object(r, "latest", return_value="0.10.0"), patch.object(
                r, "release", side_effect=lambda v: ("a"*40, package(v))):
            before = r.package_files(self.home)
            code, text = self.check()
            self.assertEqual(code, 0)
            self.assertIn("Latest stable: 0.10.0", text)
            self.assertIn("Target factory contract: 2", text)
            self.assertIn("New workflow tools", text)
            self.assertIn("upgrade --preview", text)
            self.assertEqual(before, r.package_files(self.home))
            (self.root / "SKILL.md").write_text("custom")
            (self.root / "extra.md").touch()
            (self.root / "references/run-folder.md").unlink()
            code, text = self.check()
            self.assertEqual(code, 1)
            for name in ("SKILL.md", "extra.md", "references/run-folder.md"):
                self.assertIn(name, text)

    def test_unverifiable_and_offline(self):
        with patch.object(r, "latest", side_effect=OSError):
            self.assertIn("unknown", self.check()[1])
        with patch.object(r, "latest", return_value="0.1.0"), patch.object(
                r, "release", side_effect=OSError) as load:
            for raw in (b"{}", package("0.2.0-dev.1")["core.json"]):
                (self.root / "core.json").write_bytes(raw)
                self.assertIn("Could not verify", self.check()[1])
            load.assert_not_called()
        with patch.object(r, "metadata", return_value={"tag_name": "v1.0.0", "draft": False,
                                                       "prerelease": True}):
            self.assertRaises(ValueError, r.latest)

    def test_release_validation(self):
        sha = "a"*40
        files = package("0.1.0")
        responses = [{"tag_name": "v0.1.0", "prerelease": False, "draft": False},
                     {"object": {"type": "commit", "sha": sha}},
                     {"truncated": False, "tree": [{"path": "skills/rigger", "sha": r.git_hash(files)}]}]
        with patch.object(r, "metadata", side_effect=responses), patch.object(
                r, "fetch", return_value=archive(files, sha)):
            self.assertEqual(r.release("0.1.0"), (sha, files))
        for bad in (dict(files, extra=b"1"), {"../outside": b"2"}, package("1.0.0")):
            with patch.object(r, "metadata", side_effect=responses), patch.object(
                    r, "fetch", return_value=archive(bad, sha)):
                self.assertRaises(ValueError, r.release, "0.1.0")
        self.assertRaises(ValueError, r.unpack, archive(files, "b"*40), sha)

    def test_weekly_opt_in(self):
        def use(day):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                r.notices(self.root, "notice", now=day*86400)
            return output.getvalue()
        with patch.object(r, "fetch", return_value=b'{"tag_name":"v0.2.0","draft":false,"prerelease":false}') as get:
            self.assertFalse(use(0))
            self.assertFalse(self.cache.exists())
            get.assert_not_called()
            r.notices(self.root, "on")
            self.assertIn("0.2.0", use(0))
            self.assertFalse(use(6))
            get.assert_called_once_with(r.API + "/releases/latest")
            self.assertFalse(use(7))
            self.assertEqual(get.call_count, 2)
            get.return_value = get.return_value.replace(b"0.2.0", b"0.2.1")
            self.assertIn("0.2.1", use(14))
            r.notices(self.root, "off")
            self.assertFalse(use(21))
            self.assertEqual(get.call_count, 3)
            self.assertFalse(self.cache.exists())

    def test_off_while_checking_and_simultaneous_use(self):
        def concurrent():
            r.notices(self.root, "notice", now=1)
            r.notices(self.root, "off")
            return "0.2.0"
        r.notices(self.root, "on")
        with patch.object(r, "latest", side_effect=concurrent) as fetch:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                r.notices(self.root, "notice", now=0)
            self.assertEqual(output.getvalue(), "")
            self.assertFalse(self.cache.exists())
            fetch.assert_called_once()
