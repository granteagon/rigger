"""Private recorded coordination. Checkpoint zero is the brief, then one per event.

The caller validates the meanings of the brief and events before recording them.
The checksum catches accidental edits. It does not authenticate an owner.
"""
import hashlib
import json
from pathlib import Path
import re
import secrets
import stat

from task import ID, directory, private, publish, require

EVENT_LIMIT = 1024
RECORD_LIMIT = 512 * 1024
RUN_LIMIT = 8 * 1024 * 1024


def _root(create=False):
    home = Path.home()
    require(home.is_absolute() and not home.is_symlink(), "expected an absolute home without links")
    return directory(directory(home / ".rigger", create) / "coordination", create)


def _wire(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False).encode()


def _record(run, number, data):
    require(isinstance(data, dict), "expected a coordination object")
    row = dict(version=1, run=run, number=number, data=data)
    row["checksum"] = hashlib.sha256(_wire(row)).hexdigest()
    size = len(_wire(row))
    require(size <= RECORD_LIMIT, "coordination record too large")
    return row, size


def create(brief):
    run = "c-" + secrets.token_hex(8)
    row, size = _record(run, 0, brief)
    require(size <= RUN_LIMIT, "coordination history too large")
    folder = _root(create=True) / run
    folder.mkdir(mode=0o700)
    publish(folder / "00000000.json", row)
    return run


def _history(run):
    require(isinstance(run, str) and re.fullmatch("c-" + ID, run), "invalid coordination ID")
    folder = directory(_root() / run)
    records = []
    total = 0
    for number, path in enumerate(sorted(folder.glob("*.json"))):
        require(number <= EVENT_LIMIT and path.name == f"{number:08d}.json",
                "missing or unexpected coordination checkpoint")
        with private(path, stat.S_ISREG).open("rb") as stream:
            raw = stream.read(RECORD_LIMIT + 1)
        total += len(raw)
        require(len(raw) <= RECORD_LIMIT and total <= RUN_LIMIT, "coordination history too large")
        row = json.loads(raw.decode())
        require(isinstance(row, dict) and isinstance(row.get("data"), dict),
                "missing coordination data")
        expected, _ = _record(run, number, row["data"])
        require(raw == _wire(expected), "damaged coordination checkpoint")
        records.append(row["data"])
    require(records, "missing coordination brief")
    return folder, total, records


def load(run):
    """Read only the selected run. Never create state during inspection."""
    _, _, records = _history(run)
    return records[0], records[1:]


def append(run, index, event):
    """The expected index counts events, excluding the brief."""
    require(type(index) is int and 0 <= index < EVENT_LIMIT, "invalid or exhausted coordination index")
    folder, total, records = _history(run)
    require(len(records) == index + 1, "stale coordination index, resume first")
    row, size = _record(run, index + 1, event)
    require(total + size <= RUN_LIMIT, "coordination history too large")
    try:
        publish(folder / f"{index + 1:08d}.json", row)
    except FileExistsError as exc:
        raise ValueError("stale coordination index, resume first") from exc
