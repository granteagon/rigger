"""Owner-private intake receipts. The host interprets the message and performs work."""
import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import stat
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import knowledge
from task import directory, private, publish, read, require, text
from core_update import exclusive
from workspace import current, fields, git, identifier, mapping, space_path

LIMIT = 256 * 1024
WORK = ("execute", "investigate", "refine", "consult")
CLOSED = ("done", "remembered", "withdrawn")


def unique_fields(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON field")
    return obj


def context(scope):
    if scope == "personal":
        return scope, {}
    if scope == "repo":
        common = Path(git(Path.cwd(), "--path-format=absolute", "--git-common-dir"))
        return knowledge.digest(["repo", str(common.resolve(strict=True))]), {}
    space, sep, reader = scope.partition(":")
    require(sep and identifier(reader), "select personal, repo or SPACE:WORKFLOW")
    base = space_path(space)
    _, spec = current(base)
    require(reader in spec["workflows"], "unknown reader")
    view = knowledge.recall(spec, knowledge.journal(base)[0], reader)
    return knowledge.digest([scope, knowledge.context(spec, reader)]), knowledge.dependencies(view)


def folder(scope, create=False):
    path = Path.home()
    require(path.is_absolute() and not path.is_symlink(), "unsafe home")
    for name in (".rigger", "intake", scope):
        path = path / name
        if not create and not path.is_symlink() and not path.exists():
            return None
        directory(path, create)
    return path


def keys(values):
    require(isinstance(values, list) and all(map(identifier, values))
            and len(values) == len(set(values)), "expected distinct IDs")
    return values


def validate(brief):
    fields(brief, ["id", "units", "items"], ["ignored"])
    units = mapping(brief["units"])
    items = mapping(brief["items"])
    ignored = mapping(brief.get("ignored", {}))
    require(identifier(brief["id"]) and units and items and all(map(text, units.values()))
            and all(map(text, ignored.values())), "supply a message ID, source labels and items")
    covered = set()
    for item in items.values():
        fields(item, ["from", "summary", "route", "owner", "priority", "why", "next"],
               ["change", "after", "uses", "decisions"])
        require(all(text(item[k]) for k in ("summary", "owner", "why", "next"))
                and type(item["priority"]) is int and 1 <= item["priority"] <= 4
                and item["route"] in WORK + ("decide", "remember", "defer")
                and item.get("change", "new") in ("new", "repeat", "replace", "withdraw"),
                "invalid intent, priority or disposition")
        require(keys(item["from"]), "link each item to its source")
        covered.update(item["from"])
        for name in ("after", "uses", "decisions"):
            keys(item.get(name, []))
    require(covered.isdisjoint(ignored) and covered | ignored.keys() == units.keys(),
            "account for every source unit exactly as mapped or excluded")


def blockers(rows, decisions):
    # Invalidate downstream results even if they were already delivered.
    changes = {}
    for key, row in rows.items():
        if row["status"] == "withdrawn":
            continue
        reasons = [k for k, rev in row["pins"].items()
                   if rows[k]["revision"] != rev or rows[k]["status"] == "withdrawn"]
        reasons += ["decision:" + k for k, rev in row["knowledge"].items()
                    if decisions.get(k) != rev]
        if reasons:
            changes[key] = reasons
    while True:
        more = {k: sorted(row["pins"].keys() & changes.keys()) for k, row in rows.items()
                if k not in changes and row["status"] != "withdrawn"
                and row["pins"].keys() & changes.keys()}
        if not more:
            return changes
        changes.update(more)


def waiting(row, rows):
    return [k for k in row.get("after", []) if rows[k]["status"] not in ("done", "remembered")]


def merge(rows, brief, decisions):
    updated = set()
    for key, item in brief["items"].items():
        change = item.get("change", "new")
        old = rows.get(key)
        require((old is None) == (change == "new"), "reconcile the existing subject first")
        if change == "repeat":
            require(old["status"] != "withdrawn" and old["route"] == item["route"],
                    "repeat cannot reactivate or redirect")
            for field in ("after", "uses", "decisions"):
                require(field not in item or set(item[field]) == set(old.get(field, [])),
                        "replace to change dependencies")
            old["priority"] = min(old["priority"], item["priority"])
            continue
        require(not old or old["status"] != "running", "recover and pause active work first")
        if change == "withdraw":
            require(old["status"] != "withdrawn", "already withdrawn")
            rows[key] = dict(status="withdrawn", revision=old["revision"] + 1, pins={},
                             knowledge={}, dump=brief["id"], priority=item["priority"])
            continue
        status = {"remember": "remembered", "decide": "decision", "defer": "deferred"}
        rows[key] = dict(item, dump=brief["id"], revision=old["revision"] + 1 if old else 1,
                         status=status.get(item["route"], "ready"), pins={}, knowledge={})
        updated.add(key)
    for key in updated:
        row = rows[key]
        for dep in row.get("after", []) + row.get("uses", []):
            require(dep in rows and rows[dep]["status"] != "withdrawn", "unknown or retired input")
            row["pins"][dep] = rows[dep]["revision"]
        for name in row.get("decisions", []):
            require(name in decisions, "decision unavailable to this reader")
            row["knowledge"][name] = decisions[name]
        require(row["route"] != "remember" or not row.get("after"), "context cannot await work")
    pending = {k: set(r["pins"]) for k, r in rows.items()}
    while pending:
        leaves = {k for k, deps in pending.items() if deps.isdisjoint(pending)}
        require(leaves, "circular dependencies")
        for k in leaves:
            del pending[k]


def advance(rows, event, decisions, number):
    fields(event, ["op", "key", "evidence"], ["next", "run"])
    key, op = event["key"], event["op"]
    require(identifier(key) and key in rows and text(event["evidence"]), "item and evidence required")
    row = rows[key]
    status = row["status"]
    require(status not in CLOSED, "closed item")
    if op not in ("hold", "link"):
        require(key not in blockers(rows, decisions) and not waiting(row, rows), "recheck inputs first")
    if op == "claim":
        require(status == "ready" and row["route"] in WORK, "item is not ready")
        row.update(status="running", attempt=number)
    elif op == "link":
        require(status in ("running", "held") and "attempt" in row
                and text(event.get("run")) and "run" not in row,
                "link one verified child receipt")
        row["run"] = event["run"]
    elif op == "hold":
        require(text(event.get("next")), "state the blocker and next check")
        row.update(status="held", next=event["next"])
    elif op == "resume":
        require(status == "held" and row["route"] in WORK and text(event.get("next")),
                "only resume held work")
        row.update(status="ready", next=event["next"])
    elif op == "done":
        require(status == "running", "claim before completion")
        row.update(status="done", next="Closed")
    else:
        raise ValueError("unknown transition")
    row["evidence"] = event["evidence"]


class Journal:
    def __init__(self, scope, decisions):
        self.scope = scope
        self.decisions = decisions
        self.rows = {}
        self.dumps = {}
        self.events = []
        self.previous = None
        base = folder(scope)
        if base:
            for path in sorted(base.glob("*.json")):
                require(path.name == f"{len(self.events) + 1:08d}.json", "missing intake checkpoint")
                require(private(path, stat.S_ISREG).stat().st_size <= LIMIT, "oversized checkpoint")
                record = json.loads(path.read_bytes(), object_pairs_hook=unique_fields)
                require(isinstance(record, dict) and record.pop("digest", None) == knowledge.digest(record)
                        and record.get("scope") == scope and record.get("previous") == self.previous
                        and record.get("version") == 1, "damaged intake journal")
                self.apply(record)
            # A chain alone cannot distinguish a missing last claim from no claim.
            # Check markers after loading the snapshot. A concurrent start may
            # require a fresh read, but can never make the older item executable.
            for marker in base.glob("*.claim"):
                number = int(marker.stem)
                require(0 < number <= len(self.events)
                        and self.events[number - 1]["event"]["op"] == "claim"
                        and read(marker) == knowledge.digest(self.events[number - 1]),
                        "missing claim checkpoint, reconcile child receipts before resuming")

    def apply(self, record):
        event = record["event"]
        op = event["op"]
        if op in ("capture", "capture-only"):
            brief = event["brief"]
            validate(brief)
            name = brief["id"]
            require(name not in self.dumps, "duplicate message ID")
            self.dumps[name] = dict(brief=brief, mode=op, at=record["at"])
            if op == "capture":
                merge(self.rows, brief, record["decisions"])
        elif op in ("adopt", "dismiss"):
            name = event["dump"]
            require(text(event.get("evidence")) and identifier(name) and name in self.dumps
                    and self.dumps[name]["mode"] == "capture-only", "select a pending capture")
            if op == "adopt":
                require(event["index"] == self.dumps[name]["index"], "stale draft, reconcile again")
                merge(self.rows, self.dumps[name]["brief"], record["decisions"])
            self.dumps[name]["mode"] = op
        else:
            advance(self.rows, event, record["decisions"], len(self.events) + 1)
        if op == "capture-only":
            self.dumps[name]["index"] = len(self.events) + 1
        if op in ("capture", "adopt"):
            receipt = self.dumps[name]
            receipt["versions"] = {k: self.rows[k]["revision"] for k in receipt["brief"]["items"]}
        self.events.append(record)
        self.previous = knowledge.digest(record)

    def write(self, index, event):
        if event["op"] in ("capture", "capture-only"):
            validate(event["brief"])
            name = event["brief"]["id"]
            if name in self.dumps:
                original = next(r["event"] for r in self.events
                                if r["event"].get("brief", {}).get("id") == name)
                require(original == event, "message ID reused with different content")
                return
        require(index == len(self.events), "stale intake, inspect first")
        # Retain only relevant approved revision numbers, never an entire reader projection.
        needed = {k for row in self.rows.values() for k in row["knowledge"]}
        brief = event.get("brief", {})
        if event["op"] == "adopt":
            brief = self.dumps.get(event["dump"], {}).get("brief", {})
        needed.update(k for row in brief.get("items", {}).values() for k in row.get("decisions", []))
        record = dict(version=1, previous=self.previous, scope=self.scope, at=int(time.time()),
                      decisions={k: self.decisions[k] for k in needed if k in self.decisions}, event=event)
        require(len(json.dumps(record).encode()) + 100 <= LIMIT, "intake event too large")
        self.apply(record)
        path = folder(self.scope, True) / f"{index + 1:08d}.json"
        publish(path, dict(record, digest=self.previous))
        if event["op"] == "claim":
            # No start is authorized until both writes return successfully.
            publish(path.with_suffix(".claim"), self.previous)

    def history(self, dump, selected):
        for record in self.events:
            event = record["event"]
            if event.get("key") in selected or event.get("dump") == dump:
                yield dict(at=record["at"], event=event)
            elif event["op"] in ("capture", "adopt"):
                name = event["brief"]["id"] if event["op"] == "capture" else event["dump"]
                items = self.dumps[name]["brief"]["items"]
                shared = {k: v for k, v in items.items() if k in selected}
                if shared and name != dump:
                    yield dict(at=record["at"], dump=name, items=shared)

    def view(self, action, dump=None):
        changed = blockers(self.rows, self.decisions)
        out = dict(index=len(self.events))
        selected = self.rows.keys()
        if dump is not None:
            require(identifier(dump) and dump in self.dumps, "unknown intake")
            out["receipt"] = self.dumps[dump]
            selected = self.dumps[dump]["brief"]["items"].keys()
            if self.dumps[dump]["mode"] in ("capture-only", "dismiss"):
                selected = ()
        else:
            out["pending"] = {name: data["brief"]["items"] for name, data in self.dumps.items()
                              if data["mode"] == "capture-only"}
        result = {}
        for key in sorted(selected, key=lambda k: (self.rows[k]["priority"], k)):
            row = self.rows[key]
            status = row["status"]
            if action == "inbox" and status not in ("decision", "held", "deferred"):
                continue
            if action == "open-loops" and status in CLOSED and key not in changed:
                continue
            if action == "reconcile" and key not in changed and status != "running":
                continue
            if not dump and status == "withdrawn":
                continue
            result[key] = dict(row, recheck=changed.get(key, []), waiting=waiting(row, self.rows))
        out["items"] = result
        if action == "inspect":
            out["sources"] = {name: list(d["brief"]["items"]) for name, d in self.dumps.items()}
        if action in ("inspect", "receipt", "capture", "capture-only", "adopt", "dismiss"):
            versions = out.get("receipt", {}).get("versions", {})
            out["ready"] = [k for k, r in result.items() if r["status"] == "ready"
                            and not r["waiting"] and not r["recheck"] and action != "capture-only"
                            and (not dump or versions.get(k) == r["revision"])]
        if action == "receipt":
            out["history"] = list(self.history(dump, selected))
        return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope")
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("inspect", "inbox", "open-loops", "loose-ends", "reconcile"):
        commands.add_parser(name)
    commands.add_parser("receipt").add_argument("dump")
    for name in ("capture", "capture-only", "advance", "adopt", "dismiss"):
        cmd = commands.add_parser(name)
        cmd.add_argument("index", type=int)
        if name in ("adopt", "dismiss"):
            cmd.add_argument("dump")
    args = parser.parse_args()
    if args.action == "loose-ends":
        args.action = "open-loops"
    event = None
    if hasattr(args, "index"):
        raw = sys.stdin.buffer.read(LIMIT + 1)
        require(len(raw) <= LIMIT, "oversized input")
        data = json.loads(raw.decode(), object_pairs_hook=unique_fields)
        require(isinstance(data, dict), "expected a JSON object")
        if args.action == "advance":
            require(data.get("op") in ("claim", "link", "hold", "resume", "done"), "invalid operation")
            event = data
        elif args.action in ("adopt", "dismiss"):
            fields(data, ["evidence"])
            event = dict(data, op=args.action, dump=args.dump, index=args.index)
        else:
            event = dict(op=args.action, brief=data)
        if args.action.startswith("capture"):
            args.dump = data["id"]
    # Read stdin before taking the workspace decision/layout lock. Intake writers
    # also compete for one exclusive checkpoint number, including outside workspaces.
    lock = (exclusive(space_path(args.scope.partition(":")[0]), wait=True)
            if ":" in args.scope else nullcontext())
    with lock:
        journal = Journal(*context(args.scope))
        if event is not None:
            journal.write(args.index, event)
        result = journal.view("inspect" if args.action == "advance" else args.action,
                              getattr(args, "dump", None))
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (ImportError, OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyError, TypeError) as exc:
        sys.exit(f"Intake stopped: {exc}")
