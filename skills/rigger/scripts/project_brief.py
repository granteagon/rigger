"""Read-only project discovery. The host supplies authorized evidence and judgments."""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bindings import assess, timestamp
from blueprint import CORE, unique
from task import ID, directory, history, read, require, text
import knowledge
from workspace import current, fields, identifier, mapping, space_path, strings

LIMIT = 256 * 1024
ENTRY = {"subject", "kind", "intent", "interpretation", "reason", "scope",
         "exceptions", "check", "readers", "sources"}


def preview(packet: dict) -> dict:
    fields(packet, ["project", "mode", "coverage", "entries"], ["as_of"])
    project = packet["project"]
    require(identifier(project) and packet["mode"] in ("new", "quick", "deep", "refresh"),
            "invalid project or discovery mode")
    require(isinstance(packet["coverage"], list) and isinstance(packet["entries"], list),
            "expected coverage and entries lists")
    sources, gaps = {}, {}
    for row in packet["coverage"]:
        fields(row, ["project", "source", "origin", "revision", "state"], ["binding", "account"])
        if "account" in row:
            require(text(row["account"]) and len(row["account"]) <= 500,
                    "supply a short private account of the source")
        key = row["source"]
        require(row["project"] == project and identifier(key) and key not in sources,
                "unmatched project or duplicate source")
        require(row["origin"] in ("owner", "assistant", "observation", "customer", "document")
                and text(row["revision"]) and row["state"] in ("read", "partial", "unavailable"),
                "invalid source coverage")
        sources[key] = row
        if row["state"] != "read":
            gaps[key] = dict(source=key, coverage=row["state"])
        if "binding" in row:
            report = assess({"as_of": packet.get("as_of"), "bindings": [row["binding"]]}, [key])
            check = report["checks"][0]
            if check["use"] == "gap":
                gaps[key] = dict(check, coverage=row["state"])
    overview = dict(project=project, mode=packet["mode"], coverage=list(sources.values()), context=[])
    proposals, questions, seen = [], [], set()
    for row in packet["entries"]:
        fields(row, ENTRY, ["question"])
        require(all(text(row[k]) for k in row.keys() - {"sources", "readers"})
                and identifier(row["subject"]) and row["subject"] not in seen,
                "provide one entry per subject with its conflicting evidence")
        seen.add(row["subject"])
        require(row["kind"] in ("standard", "observation", "hypothesis", "history"),
                "unknown kind of knowledge")
        require(strings(row["readers"]) and all(map(identifier, row["readers"])),
                "invalid proposed readers")
        refs = row["sources"]
        require(isinstance(refs, list) and refs and all(identifier(k) and k in sources for k in refs),
                "unknown supporting source")
        entry = dict(row, sources=list(dict.fromkeys(refs)))
        if any(k in gaps for k in refs):
            entry.setdefault("question", "Which current source resolves the missing evidence?")
        if row["kind"] == "standard":
            if not any(sources[k]["origin"] == "owner" for k in refs):
                entry.setdefault("question", "Does the owner intend this as a standing requirement?")
            if not row["readers"]:
                entry.setdefault("question", "Which workflows should use this requirement?")
        if "question" in entry or row["kind"] == "hypothesis":
            questions.append(entry)
        elif row["kind"] == "standard":
            proposals.append(entry)
        else:
            overview["context"].append(entry)
    return dict(overview=overview, proposals=proposals, questions=questions, gaps=list(gaps.values()))


def decision(entry: dict, target: dict) -> dict:
    """Format one proposal for the existing journal. Approval stays with the host."""
    fields(target, ["id", "revision", "owner", "scope", "layout"])
    require(entry["kind"] == "standard" and "question" not in entry,
            "resolve the proposed standard first")
    value = "\n".join([entry["interpretation"], "Applies to " + entry["scope"],
                       "Reason — " + entry["reason"], "Exceptions — " + entry["exceptions"],
                       "Check — " + entry["check"]])
    return dict(id=target["id"], revision=target["revision"], owner=target["owner"],
                subject=entry["subject"], scope=target["scope"], audience=entry["readers"],
                value=value, rationale=entry["intent"], status="approved",
                evidence=json.dumps(entry["sources"], sort_keys=True),
                approval=knowledge.PENDING_APPROVAL)


def project_decision(space, packet):
    fields(packet, ["brief", "subject", "target"])
    view = preview(packet["brief"])
    require(view["overview"]["project"] == space, "brief belongs to another project")
    matches = [e for e in view["proposals"] if e["subject"] == packet["subject"]]
    require(len(matches) == 1, "select one resolved standard")
    entry = matches[0]
    sources = [{k: row[k] for k in ("source", "origin", "revision")}
               for row in view["overview"]["coverage"] if row["source"] in entry["sources"]]
    row = decision(dict(entry, sources=sources), packet["target"])
    base = space_path(space)
    layout, spec = current(base)
    expected = packet["target"]["layout"]
    require(type(expected) is int and expected == layout, "recheck the current layout")
    knowledge.decide(base, layout, spec, row, None, False)
    return row


def repository():
    """Locate the existing authority. Never follow Markdown links or create state."""
    from factory_upgrade import git, read, resolve

    root = git("--show-toplevel")
    state = git("--path-format=absolute", "--git-common-dir") / "rigger"
    require(not state.is_symlink(), "linked factory state")
    info = json.loads(read(state / "factory.json"), object_pairs_hook=unique)
    delivery, catalog = resolve(info, state, root, CORE["factory_contract"])
    require(read(delivery).strip() and read(catalog).strip(), "empty delivery skill or catalog")

    def location(key):
        return {field: info[key][field] for field in ("anchor", "path")}

    return dict(mode=info["mode"], delivery=location("delivery_skill"),
                catalog=location("specialist_catalog"), data=location("data_root"))


def snapshot(data):
    fields(data, ["project", "reader", "decisions", "coverage", "as_of"],
           ["conflicts", "findings", "learning", "frozen"])
    require(identifier(data["reader"]) and
            all(type(n) is int and n > 0 for n in mapping(data["decisions"]).values()),
            "invalid reader or decision revision")
    require(strings(data.get("conflicts", [])) and isinstance(data.get("findings", []), list)
            and type(data.get("frozen", False)) is bool
            and data.get("learning", "on-demand") in ("off", "on-demand", "batch", "continuous"),
            "invalid review settings")
    timestamp(data["as_of"])
    for finding in data.get("findings", []):
        fields(finding, ["subject", "kind", "reason"])
        require(identifier(finding["subject"]) and text(finding["reason"]) and
                finding["kind"] in ("correction", "exception", "dispute"), "invalid finding")
    return preview(dict(project=data["project"], mode="refresh", entries=[],
                        coverage=data["coverage"], as_of=data["as_of"]))


def review(previous: dict, current: dict) -> dict:
    """Compare two authorized receipts. A missing baseline never implies a change."""
    view = snapshot(current)
    result = dict(changed=[], disputed=[], stale=[], proposals=[])
    if previous is None:
        result["stale"].append(dict(id=current["project"], reason="No previous review receipt"))
    else:
        snapshot(previous)
        require(all(previous[k] == current[k] for k in ("project", "reader")),
                "cannot compare different projects or readers")
        require(timestamp(previous["as_of"]) <= timestamp(current["as_of"]), "older current snapshot")
        prior_sources = {s["source"]: s for s in previous["coverage"]}
        sources = {s["source"]: s for s in current["coverage"]}
        for kind, before, after in (
            ("decision", previous["decisions"], current["decisions"]),
            ("source", {k: s["revision"] for k, s in prior_sources.items()},
             {k: s["revision"] for k, s in sources.items()}),
        ):
            for key in sorted(before.keys() | after.keys()):
                if before.get(key) == after.get(key):
                    continue
                result["changed"].append(dict(id=key, kind=kind, before=before.get(key),
                                              after=after.get(key), reason="Recheck affected work"))
                if kind == "source" and key not in after:
                    result["stale"].append(dict(id=key, reason="Source no longer covered"))
        for key, source in sources.items():
            if "binding" in prior_sources.get(key, {}) and "binding" not in source:
                result["stale"].append(dict(id=key, reason="Missing current source assessment"))
    for gap in view["gaps"]:
        if gap.get("state") == "disputed":
            result["disputed"].append(dict(id=gap["source"], reason="Source disputed"))
        if gap.get("state") != "disputed" or gap.get("freshness") != "current" or gap["coverage"] != "read":
            reason = gap.get("freshness", gap["coverage"])
            if reason == "current":
                reason = gap["coverage"] if gap["coverage"] != "read" else "unavailable"
            result["stale"].append(dict(id=gap["source"], reason=reason))
    for subject in current.get("conflicts", []):
        result["disputed"].append(dict(id=subject, reason="Conflicting approved decisions"))
    for finding in current.get("findings", []):
        item = dict(id=finding["subject"], reason=finding["reason"])
        if finding["kind"] == "dispute":
            result["disputed"].append(item)
        elif (finding["kind"] == "correction" and current.get("learning") != "off"
              and not current.get("frozen", False) and finding not in (previous or {}).get("findings", [])):
            result["proposals"].append(item)
    return result


def proposed_impact(space, row):
    """Owner-only. Compare projections without publishing or returning private values."""
    base = space_path(space)
    layout, spec = current(base)
    latest, _, event = knowledge.prepare(base, layout, spec, row)
    key = row["id"]
    proposed = {**latest, key: event}
    readers, conflicts = {}, []
    for name in spec["workflows"]:
        old = knowledge.recall(spec, latest, name)
        new = knowledge.recall(spec, proposed, name)
        if row["subject"] in new["conflicts"]:
            conflicts.append(name)
        if new != old:
            readers[name] = new
    potential, reviewed, unknown = [], [], 0
    for folder in sorted(directory(base / "runs").iterdir()):
        try:
            require(re.fullmatch(ID, folder.name), "unexpected run")
            start = read(directory(folder) / "00000000.json")
            run = space + "/" + folder.name
            require(start["run"] == run and start["step"] == "start", "wrong checkpoint")
            name = start["selection"]["workflow"]
            if name not in spec["workflows"]:
                unknown += 1
                continue
            pins = start["decisions"]
            require(isinstance(pins, dict), "unknown pins")
            # A conflict may hide a previously cited rule in both projections.
            if key not in pins:
                if name not in readers:
                    continue
                if name not in conflicts and not knowledge.changes(start, readers[name]):
                    continue
            records, _ = history(folder, run)
            potential.append(dict(run=run, workflow=name, pinned=pins.get(key)))
            if any(item["step"] == "reviewed" and key in item.get("trace", {}).get("decisions", {})
                   for item in records):
                reviewed.append(run)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            unknown += 1
    return dict(id=key, layout=layout, readers=sorted(readers), conflicts=sorted(conflicts),
                potential=potential, reviewed=reviewed, unknown=unknown)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("preview")
    commands.add_parser("repository")
    commands.add_parser("decision").add_argument("space")
    commands.add_parser("impact").add_argument("space")
    commands.add_parser("review")
    args = parser.parse_args()
    if args.operation == "repository":
        print(json.dumps(repository()))
        return
    raw = sys.stdin.buffer.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "project brief too large")
    packet = json.loads(raw.decode(), object_pairs_hook=unique)
    if args.operation == "review":
        fields(packet, ["previous", "current"])
        result = review(packet["previous"], packet["current"])
    elif args.operation == "impact":
        result = proposed_impact(args.space, packet)
    elif args.operation == "decision":
        result = project_decision(args.space, packet)
    else:
        result = preview(packet)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Project brief stopped: {exc}")
