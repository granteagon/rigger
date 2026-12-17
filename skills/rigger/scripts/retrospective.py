"""Compare selected workspace runs. No automatic changes or external reads."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import fingerprint, unique
import knowledge
from task import ID, directory, history, publish, read, require
from workspace import check_new_routes, configure, current, fields, identifier, layout, same_layout, space_path, strings

MARKER = "Rigger observation "
AXES = ("permissions", "recall", "work", "evidence", "review")


def observation(base, spec, run, evidence):
    prefix, _, key = run.partition("/")
    require(prefix == base.name and re.fullmatch(ID, key), "select a run in this workspace")
    records, pending = history(directory(directory(base / "runs") / key), run)
    require(not pending, "finish the retrospective first")
    evidence[run] = fingerprint(records)
    first = records[0]
    selected = first["selection"]
    flow = selected["workflow"]
    factory = selected["factory"]
    require(flow in spec["workflows"] and spec["workflows"][flow]["factory"] == factory
            and spec["workflows"][flow]["purpose"] == selected["purpose"]
            and spec["factories"][factory].get("discipline") == selected.get("discipline")
            and spec["factories"][factory]["owner"] == selected["owner"], "reader context changed")
    line = records[-1]["content"].splitlines()[-1]
    if not line.startswith(MARKER):
        return None
    row = json.loads(line[len(MARKER):], object_pairs_hook=unique)
    fields(row, ["practice"], [*AXES, "group"])
    require(all(map(identifier, row.values())), "use short observation IDs")
    return dict(row, workflow=flow, factory=factory, run=run)


def stable(rows, field):
    values = {row.get(field) for row in rows}
    return values.pop() if len(values) == 1 else None


def compare(rows, focus):
    practices = {row["practice"] for row in rows}
    if len(practices) != 2 or focus not in practices:
        return None
    a = [r for r in rows if r["practice"] == focus]
    b = [r for r in rows if r["practice"] != focus]
    if min(len(a), len(b)) < 2 or not all(stable(group, "workflow") for group in (a, b)):
        return None
    delta = {}
    for field in AXES:
        left, right = stable(a, field), stable(b, field)
        if left and right and left != right:
            delta[field] = {focus: left, b[0]["practice"]: right}
    if a[0]["factory"] != b[0]["factory"]:
        if not stable(rows, "group"):
            return None
        return "discipline", {"group": stable(rows, "group")}
    if "permissions" in delta or "recall" in delta:
        return "factory", delta
    if a[0]["workflow"] != b[0]["workflow"]:
        return None
    if "work" in delta or "evidence" in delta:
        return "workflow", delta
    if "review" in delta:
        return "skill", delta
    return None


def propose(spec, rows, focus, name, kind):
    result = deepcopy(spec)
    selected = next(row for row in rows if row["practice"] == focus)
    flow = result["workflows"][selected["workflow"]]
    if kind == "discipline":
        require(name == stable(rows, "group"), "use the observed group")
        for key in {row["factory"] for row in rows}:
            owner = result["factories"][key]
            require(owner.get("discipline", name) == name, "cannot replace an existing discipline")
            owner["discipline"] = name
    elif kind == "skill":
        require(name in spec.get("specialists", {}), "select an approved workspace specialist")
        if name not in flow.setdefault("specialists", []):
            flow["specialists"].append(name)
    else:
        require(name not in spec["workflows"], "choose an unused workflow ID")
        factory = selected["factory"]
        if kind == "factory":
            require(name not in spec["factories"], "choose an unused factory ID")
            result["factories"][name] = {"owner": spec["factories"][factory]["owner"]}
            factory = name
        # A new route starts without resources, handoffs, grants or inherited knowledge.
        result["workflows"][name] = {"factory": factory, "purpose": focus.replace("-", " ")}
    return layout(result)


def structure(spec, names):
    result = {}
    for name in sorted(names & spec["workflows"].keys()):
        flow = spec["workflows"][name]
        factory = flow["factory"]
        result[name] = {"factory": factory, "discipline": spec["factories"][factory].get("discipline"),
                        "purpose": flow["purpose"], "skills": flow.get("specialists", []),
                        "references": flow.get("uses", {}), "handoffs": list(flow.get("handoffs", {}))}
    return result


def preview(base, packet):
    fields(packet, ["runs", "focus", "name"])
    runs, focus, name = packet["runs"], packet["focus"], packet["name"]
    require(strings(runs) and 1 <= len(runs) <= 100 and identifier(focus) and identifier(name),
            "select unique run IDs, a practice and a proposed name")
    revision, spec = current(base)
    evidence = {}
    rows = [observation(base, spec, run, evidence) for run in sorted(runs)]
    match = compare(rows, focus) if all(rows) else None
    if not match:
        return {"suggestion": None, "reason": "No repeated boundary in these runs."}, None
    kind, delta = match
    signature = fingerprint([kind, sorted({(r["practice"], r["workflow"]) for r in rows}), delta])
    folder = base / "declined"
    if folder.exists() or folder.is_symlink():
        path = directory(folder) / (signature + ".json")
        if path.exists() or path.is_symlink():
            require(read(path) == {"declined": signature}, "invalid decline record")
            return {"suggestion": None, "reason": "Previously declined."}, None
    after = propose(spec, rows, focus, name, kind)
    check_new_routes(base, spec, after)
    if after == spec:
        return {"suggestion": None, "reason": "Already in place."}, None
    factories = {r["factory"] for r in rows}
    names = {r["workflow"] for r in rows} | (after["workflows"].keys() - spec["workflows"].keys())
    if kind == "discipline":
        names.update(k for k, v in spec["workflows"].items() if v["factory"] in factories)
    latest, count = knowledge.journal(base)
    affected, gains = {}, {}
    # An authority change can alter recall even for readers outside the group.
    for key in spec["workflows"]:
        old = knowledge.recall(spec, latest, key)
        new = knowledge.recall(after, latest, key)
        if old != new:
            before_ids, after_ids = knowledge.dependencies(old), knowledge.dependencies(new)
            affected[key] = {"lost": sorted(before_ids.keys() - after_ids.keys()),
                             "conflicts_changed": old["conflicts"] != new["conflicts"]}
            if after_ids.keys() - before_ids.keys():
                gains[key] = sorted(after_ids.keys() - before_ids.keys())
    affected_runs, recheck, handoffs = [], [], []
    for folder in sorted(directory(base / "runs").iterdir()):
        require(re.fullmatch(ID, folder.name), "unexpected run folder")
        start = read(directory(folder) / "00000000.json")
        run = base.name + "/" + folder.name
        require(start["run"] == run, "run header mismatch")
        workflow = start["selection"]["workflow"]
        if workflow not in spec["workflows"]:
            continue
        if knowledge.context(spec, workflow) != knowledge.context(after, workflow):
            affected_runs.append(run)
        if workflow in affected:
            recheck.append(run)
        if start["selection"].get("handoffs") and same_layout(base, start["layout"], revision, spec):
            handoffs.append(run)
    report = {"suggestion": kind, "workspace": base.name, "revision": revision, "differences": delta,
              "citations": rows, "before": structure(spec, names), "after": structure(after, names),
              "decision_changes": affected, "new_access": sorted(gains), "history_moved": False,
              "visibility_gains": gains, "runs_to_recheck": recheck, "handoffs_paused": handoffs,
              "runs_becoming_read_only": affected_runs,
              "context_changes": sorted(k for k in names if k in spec["workflows"]
                                        and knowledge.context(spec, k) != knowledge.context(after, k)),
              "pattern": signature}
    if gains:
        report["blocked"] = "Resolve restored decision access with the owners before changing the layout."
        return report, None
    report["digest"] = fingerprint([report, spec, after, count, latest, packet, evidence])
    return report, after


def undo(base, token):
    require(re.fullmatch("[a-f0-9]{64}", token), "invalid adoption ID")
    receipt = read(directory(base / "adoptions") / (token + ".json"))
    number, spec = current(base)
    require(number == receipt["revision"] and fingerprint(spec) == receipt["after"]
            and fingerprint(knowledge.journal(base)) == receipt["journal"],
            "layout or decisions changed since adoption")
    folder = directory(base / "layouts")
    prior = layout(read(folder / f"{number - 1:08d}.json"))
    require(fingerprint(prior) == receipt["before"], "previous layout changed")
    publish(folder / f"{number + 1:08d}.json", prior)
    return {"workspace": base.name, "revision": number + 1, "restored": number - 1}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["preview", "decline", "apply", "undo"])
    parser.add_argument("space")
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    base = space_path(args.space)
    if args.operation == "undo":
        require(args.digest, "select an approved adoption to undo")
        return undo(base, args.digest)
    raw = sys.stdin.buffer.read(65537)
    require(len(raw) <= 65536, "selection too large")
    packet = json.loads(raw.decode(), object_pairs_hook=unique)
    report, after = preview(base, packet)
    if args.operation == "preview":
        return report
    require(after and report["digest"] == args.digest, "missing, stale or declined preview")
    if args.operation == "decline":
        pattern = report["pattern"]
        publish(directory(base / "declined", True) / (pattern + ".json"), {"declined": pattern})
        return {"declined": True, "revision": report["revision"]}
    revision, spec = current(base)
    require(revision == report["revision"], "layout changed")
    receipt = {"revision": revision + 1, "before": fingerprint(spec), "after": fingerprint(after),
               "journal": fingerprint(knowledge.journal(base))}
    path = directory(base / "adoptions", True) / (args.digest + ".json")
    if path.exists():
        require(read(path) == receipt, "different pending adoption")
    else:
        publish(path, receipt)
    result = configure(SimpleNamespace(command="revise", space=args.space, revision=revision), after)
    return dict(result, adoption=args.digest)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Retrospective stopped: {exc}")
