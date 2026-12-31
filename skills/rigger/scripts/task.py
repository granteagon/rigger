"""Private, append-only checkpoints for ordinary tasks. No project discovery."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bindings import assess

ID = r"[0-9a-f]{16}"
NEXT = {"start": ["evidence"], "evidence": ["draft"], "draft": ["revise", "reviewed"],
        "revise": ["draft"], "reviewed": ["learning"], "learning": []}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def private(path, kind):
    info = path.lstat()
    require(kind(info.st_mode) and not info.st_mode & 0o077 and
            (not hasattr(os, "getuid") or info.st_uid == os.getuid()),
            "expected private, owner-only state without links")
    return path


def directory(path, create=False):
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    return private(path, stat.S_ISDIR)


def unique(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "duplicate JSON key")
        result[name] = value
    return result


def read(path):
    return json.loads(private(path, stat.S_ISREG).read_text(encoding="utf-8"))


def publish(path, data):
    # Only one writer can publish the next checkpoint. Never truncate a prior one.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(json.dumps(data, ensure_ascii=False).encode())
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.link(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(phase, content, sources=None):
    if phase == "start":
        require(isinstance(content, dict) and set(content) == {"task", "sources"}
                and text(content["task"]) and isinstance(content["sources"], list)
                and content["sources"] and all(map(text, content["sources"])),
                "provide a task and a nonempty list of source references")
    elif phase == "evidence" and isinstance(content, dict):
        assess(content, sources)
    else:
        require(text(content), "empty checkpoint")


def history(folder, key):
    records = []
    allowed = ["start"]
    for index, path in enumerate(sorted(folder.glob("*.json"))):
        require(path.name == f"{index:08d}.json", "missing or unexpected checkpoint")
        item = read(path)
        require(isinstance(item, dict) and item.get("run") == key
                and item.get("step") in allowed, "wrong run or step")
        validate(item["step"], item.get("content"), records[0]["content"]["sources"] if records else None)
        records.append(item)
        allowed = NEXT[item["step"]]
    require(records, "missing task brief")
    return records, allowed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("start").add_argument("factory", nargs="?")
    commands.add_parser("resume").add_argument("run")
    bind = commands.add_parser("bind")
    bind.add_argument("run")
    bind.add_argument("index", type=int)
    bind.set_defaults(step="evidence")
    save = commands.add_parser("save")
    save.add_argument("run")
    save.add_argument("index", type=int)
    save.add_argument("step", choices=list(NEXT)[1:])
    args = parser.parse_args()
    start = args.action == "start"
    new = start and args.factory is None
    if start:
        brief = json.load(sys.stdin)
        require(isinstance(brief, dict), "expected a JSON brief")
        workflow = brief.pop("workflow", None)
        require(text(workflow) if new else workflow is None, "supply a workflow only for a new factory")
        validate("start", brief)
        factory = secrets.token_hex(8) if new else args.factory
        require(re.fullmatch(ID, factory), "invalid factory ID")
        key = factory + "/" + secrets.token_hex(8)
    else:
        key = args.run
        require(re.fullmatch(ID + "/" + ID, key), "invalid run ID")
        factory = key.split("/")[0]

    home = Path.home()
    require(home.is_absolute(), "expected an absolute home directory")
    root = directory(directory(home / ".rigger", new) / "tasks", new)
    base = root / factory
    if new:
        base.mkdir(mode=0o700)
        publish(base / "factory.json", {"id": factory, "workflow": workflow, "format": 1})
    info = read(directory(base) / "factory.json")
    require(isinstance(info, dict) and info.get("id") == factory and info.get("format") == 1
            and text(info.get("workflow")), "unknown factory format or identity")
    folder = base / key.split("/")[1]
    if start:
        folder.mkdir(mode=0o700)
        publish(folder / "00000000.json", {"run": key, "step": "start", "content": brief})
    records, allowed = history(directory(folder), key)
    if args.action in ("save", "bind"):
        require(args.index == len(records) and args.step in allowed, "stale or invalid step, resume first")
        sources = records[0]["content"]["sources"]
        if args.step == "evidence" and len(sources) > 1:
            require(args.action == "bind", "use bind for multi-source evidence")
        content = json.load(sys.stdin) if args.action == "bind" else sys.stdin.read().strip()
        if args.action == "bind":
            require(isinstance(content, dict), "expected a source record")
        validate(args.step, content, sources)
        publish(folder / f"{args.index:08d}.json", {"run": key, "step": args.step, "content": content})
        records, allowed = history(folder, key)
    result = {"factory": info, "run": key, "index": len(records), "next": allowed}
    if len(records) > 1 and isinstance(records[1]["content"], dict):
        result["assessment"] = assess(records[1]["content"], records[0]["content"]["sources"])
    if args.action == "resume":
        result["history"] = records
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Task stopped: {exc}")
