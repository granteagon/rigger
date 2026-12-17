"""Anonymous, read-only checks against the canonical Rigger releases."""
from contextlib import contextmanager
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time
from urllib.request import build_opener, HTTPRedirectHandler, Request
import zipfile

REPO = "granteagon/rigger"
API = f"https://api.github.com/repos/{REPO}"
WEEK = 7 * 86400
LIMIT = 16 * 1024 * 1024
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
REQUIRED = {"core.json", "SKILL.md", "scripts/inspect_core.py",
            "references/factory-lifecycle.md", "references/run-folder.md",
            "references/ticket-workflow.md", "references/specialist-memory.md"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def numbers(version):
    require(isinstance(version, str) and VERSION.fullmatch(version), "unknown or non-stable version")
    return tuple(map(int, version.split(".")))


def manifest(raw):
    obj = json.loads(raw)
    require(isinstance(obj, dict) and isinstance(obj.get("version"), str)
            and type(obj.get("factory_contract")) is int and obj["factory_contract"] > 0,
            "invalid Core manifest")
    return obj


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url):
    request = Request(url, headers={"User-Agent": "Rigger-release-check"})
    with build_opener(NoRedirect).open(request, timeout=6) as response:
        data = response.read(LIMIT + 1)
    require(len(data) <= LIMIT, "oversize release response")
    return data


def metadata(path):
    obj = json.loads(fetch(API + path))
    require(isinstance(obj, dict), "invalid GitHub response")
    return obj


def latest():
    obj = metadata("/releases/latest")
    tag = obj.get("tag_name")
    require(obj.get("draft") is False and obj.get("prerelease") is False
            and isinstance(tag, str) and tag.startswith("v"), "no verified stable release")
    numbers(tag[1:])
    return tag[1:]


def git_hash(files):
    """Reconstruct the Git tree ID for the package's regular, non-executable files."""
    def oid(kind, data):
        return hashlib.sha1(kind + b" " + str(len(data)).encode() + b"\0" + data).digest()

    def tree(entries):
        chunks = {}
        folders = {}
        for name, data in entries.items():
            top, sep, rest = name.partition("/")
            if sep:
                folders.setdefault(top, {})[rest] = data
            else:
                chunks[name] = b"100644 " + name.encode() + b"\0" + oid(b"blob", data)
        for name, group in folders.items():
            chunks[name + "/"] = b"40000 " + name.encode() + b"\0" + tree(group)
        return oid(b"tree", b"".join(chunks[key] for key in sorted(chunks)))

    return tree(files).hex()


def package_files(root):
    require(root.is_dir() and not root.is_symlink(), "expected a regular installation directory")
    files = {}
    for path in root.rglob("*"):
        require(not path.is_symlink(), "unexpected symlink in Core")
        if path.is_dir():
            continue
        require(path.is_file() and path.stat().st_size <= LIMIT, "unsafe package file")
        files[path.relative_to(root).as_posix()] = path.read_bytes()
    return files


def unpack(data, sha):
    prefix = f"rigger-{sha}/skills/rigger/"
    files = {}
    size = 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        require(archive.comment == sha.encode(), "archive revision mismatch")
        for item in archive.infolist():
            if not item.filename.startswith(prefix) or item.is_dir():
                continue
            name = item.filename[len(prefix):]
            size += item.file_size
            require(size <= LIMIT and all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._-]*", part)
                    for part in name.split("/")) and name not in files
                    and item.external_attr >> 16 in (0, stat.S_IFREG | 0o644),
                    "unsafe package member")
            files[name] = archive.read(item)
    return files


def release(version):
    numbers(version)
    route = "/tags/v" + version
    obj = metadata("/releases" + route)
    require(obj.get("tag_name") == "v" + version and obj.get("draft") is False
            and obj.get("prerelease") is False, "release is not stable")
    ref = metadata("/git/ref" + route).get("object")
    if isinstance(ref, dict) and ref.get("type") == "tag":
        require(re.fullmatch("[0-9a-f]{40}", str(ref.get("sha"))), "invalid tag")
        ref = metadata("/git/tags/" + ref["sha"]).get("object")
    require(isinstance(ref, dict) and ref.get("type") == "commit"
            and re.fullmatch("[0-9a-f]{40}", str(ref.get("sha"))), "invalid release commit")
    sha = ref["sha"]
    target = obj.get("target_commitish")
    if isinstance(target, str) and re.fullmatch("[0-9a-f]{40}", target):
        require(target == sha, "release tag moved")
    index = metadata("/git/trees/" + sha + "?recursive=1")
    require(index.get("truncated") is False and isinstance(index.get("tree"), list),
            "incomplete Git tree")
    tree = next((i.get("sha") for i in index["tree"]
                 if isinstance(i, dict) and i.get("path") == "skills/rigger"), None)
    files = unpack(fetch(f"https://codeload.github.com/{REPO}/zip/{sha}"), sha)
    require(REQUIRED <= files.keys() and git_hash(files) == tree, "incomplete or altered package")
    require(manifest(files["core.json"])["version"] == version, "tag and manifest disagree")
    return sha, files


def compare(root, files):
    actual = package_files(root)
    return sorted(k for k in actual.keys() | files.keys() if actual.get(k) != files.get(k))


def check(root):
    try:
        core = manifest((root / "core.json").read_bytes())
    except (OSError, ValueError):
        core = {}
    local = core.get("version", "unknown")
    print(f"Installed Core: {local} (factory contract {core.get('factory_contract', 'unknown')})")
    try:
        stable = latest()
    except (OSError, ValueError):
        print("Latest stable: unknown. Local modifications unverified. Retry when online.")
        return 1
    print(f"Latest stable: {stable} · https://github.com/{REPO}/releases/tag/v{stable}")
    try:
        old = numbers(local)
        sha, original = release(local)
        changed = compare(root, original)
        if changed:
            print("Local modifications:", ", ".join(changed))
            print("Preserve and reconcile local edits before updating.")
            return 1
        print("Installed files match the published release.")
        from core_update import verified_entry
        try:
            entry = verified_entry(root, sha, original)
        except ValueError as exc:
            print("Installer conflict:", exc)
            return 1
        print("Installer record verified." if entry else "No installer entry. Verified by release contents.")
        if numbers(stable) > old:
            _, target = release(stable)
            candidate = manifest(target["core.json"])
            contract = candidate["factory_contract"]
            summary = candidate.get("changes")
            if isinstance(summary, str) and summary.strip():
                print("Release summary:", json.dumps(summary[:360], ensure_ascii=True))
            changes = sorted(k for k in target.keys() | original.keys() if original.get(k) != target.get(k))
            print("Changed release files:", ", ".join(changes))
            print(f"Target factory contract: {contract}. Preview with $rigger update.")
        elif numbers(stable) == old:
            print("Core is current.")
        else:
            print("Installed Core is newer. No downgrade proposed.")
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError):
        print("Could not verify release provenance or local changes. Check the original source before updating.")
        return 1
    finally:
        print("Core updates leave factories alone. Review separately with $rigger upgrade --preview.")
    return 0


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            if path.exists():
                info = path.lstat()
                require(stat.S_ISREG(info.st_mode), "refusing to replace non-regular file")
                os.chmod(tmp.name, info.st_mode & 0o777)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def private_dir(path):
    require(not path.is_symlink(), "unsafe private directory")
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.stat()
    require(stat.S_ISDIR(info.st_mode) and (not hasattr(os, "getuid") or
            (info.st_uid == os.getuid() and not info.st_mode & 0o022)),
            "unsafe private directory permissions")
    return path


@contextmanager
def notice_lock(home):
    # Serialize only preference changes. Do not hold the lock during network access.
    try:
        import fcntl
    except ImportError as exc:
        raise ValueError("notice locking unavailable on this platform") from exc
    fd = os.open(home, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def notices(root, action, now=None):
    home = Path.home() / ".rigger"
    cache = home / "notices.json"
    if action == "notice" and not cache.exists():
        return
    private_dir(home)
    with notice_lock(home):
        require(not cache.is_symlink(), "unsafe cache")
        if action == "off":
            cache.unlink(missing_ok=True)
            return
        state = json.loads(cache.read_bytes()) if cache.exists() else {}
        require(isinstance(state, dict), "invalid notice cache")
        if action == "on":
            state["enabled"] = True
            atomic(cache, json.dumps(state).encode())
            return
        now = time.time() if now is None else now
        if state.get("enabled") is not True or now - state.get("checked", -WEEK) < WEEK:
            return
        state["checked"] = now
        claimed = json.dumps(state).encode()
        atomic(cache, claimed)
    local = manifest((root / "core.json").read_bytes())["version"]
    stable = latest()
    if numbers(stable) > numbers(local) and stable != state.get("notified"):
        with notice_lock(home):
            if cache.is_symlink() or not cache.is_file() or cache.read_bytes() != claimed:
                return
            state["notified"] = stable
            atomic(cache, json.dumps(state).encode())
            print(f"Rigger {stable} is available. Run $rigger check for compatibility and release notes.")
