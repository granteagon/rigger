"""Preview and reverse a single workflow setting. The layout revision is the commit point."""
from copy import deepcopy
import re
from types import SimpleNamespace

from blueprint import fingerprint, valid_provider
from inspection import authorize, binding
import knowledge
from task import ID, directory, history, publish, read, require, text
from workspace import bindings, configure, current, fields, identifier, layout, strings


def local(flow, change):
    if change["setting"] == "binding":
        return flow.get("bindings", {}).get(change["role"])
    return flow.get(change["setting"])


def updated(spec, change):
    result = deepcopy(spec)
    name, kind, value = change["workflow"], change["setting"], change["value"]
    flow = result["workflows"][name]
    if kind == "binding":
        role = change["role"]
        require(role in flow.get("specialists", []) and (value is None or valid_provider(value)),
                "select an attached role and a verified local skill ID")
        if value is None:
            flow.get("bindings", {}).pop(role, None)
            if not flow.get("bindings"):
                flow.pop("bindings", None)
        else:
            flow.setdefault("bindings", {})[role] = value
    elif value is None:
        flow.pop(kind, None)
    else:
        if kind == "voice":
            require(text(value) and len(value) <= 2000, "use a short local voice instruction")
        if kind == "checks":
            require(strings(value) and value, "supply named checks or null")
        flow[kind] = value
    return layout(result)


def impact(base, spec, name, view):
    active, withheld = [], 0
    for folder in sorted(directory(base / "runs").iterdir()):
        if not re.fullmatch(ID, folder.name):
            continue
        start = read(directory(folder) / "00000000.json")
        if start["selection"]["workflow"] != name:
            continue
        try:
            authorize(start, name, spec, view)
        except ValueError:
            withheld += 1
            continue
        key = base.name + "/" + folder.name
        _, pending = history(folder, key)
        if pending:
            active.append(key)
    return active, withheld


def preview(base, change, *, restoring=None, trial=None):
    fields(change, ["workflow", "setting", "value"], ["role"])
    kind, name = change["setting"], change["workflow"]
    require(kind in ("voice", "binding", "checks", "preconditions") or
            (kind == "review_blueprint" and (trial or restoring)), "unsupported setting")
    require((kind == "binding") == ("role" in change), "specify role only for binding edits")
    rev, spec = current(base)
    require(identifier(name) and name in spec["workflows"], "unknown workflow")
    flow = spec["workflows"][name]
    after = updated(spec, change)
    require(after != spec, "no setting change")
    view = knowledge.recall(spec, knowledge.journal(base)[0], name)
    active, withheld = impact(base, spec, name, view)
    conflicts = list(view["conflicts"])
    if kind == "voice" and change["value"] is not None:
        conflicts.extend(d["subject"] for d in view["decisions"] if "voice" in re.split("[-_]", d["subject"]))
    report = {"workspace": base.name, "revision": rev, "owner": spec["factories"][flow["factory"]]["owner"],
              "layer": f"workflows.{name}", "affected_readers": [name], "active_pinned_runs": active,
              "unavailable_runs": withheld, "conflicts": conflicts, "before": local(flow, change),
              "change": change, "restore_of": restoring, "trial": trial, "shared_uses": [],
              "caution": "Existing runs stay pinned. Layout changes can pause pending handoffs."}
    if kind == "preconditions" or flow.get("preconditions"):
        report["caution"] = ("History stays pinned. Changed protected selections pause production and "
                             "dependent handoffs. Recheck in a new run or restore the exact selection.")
        report["requires_recheck"] = active
        report["dependent_handoffs"] = sorted(flow.get("handoffs", {}))
    if kind == "binding":
        role = change["role"]
        old = bindings(spec, flow)[role]
        report.update(effective_before=binding(old), effective_after=binding(bindings(after, after["workflows"][name])[role]),
                      shared_uses=sorted(k for k, v in spec["workflows"].items()
                                         if k != name and bindings(spec, v).get(role) == old))
    if conflicts:
        return report, None
    point = {"workspace": base.name, "revision": rev + 1, "previous": fingerprint(spec),
             "result": fingerprint(after), "context": knowledge.context(spec, name),
             "change": change, "before": report["before"], "trial": trial,
             "review": fingerprint([report, view])}
    report["digest"] = fingerprint(point)
    return report, (point, after)


def verify_point(base, token, committed=True):
    require(re.fullmatch("[a-f0-9]{64}", token), "invalid restore point")
    row = read(directory(base / "restore-points") / (token + ".json"))
    require(fingerprint(row) == token and row["workspace"] == base.name, "damaged restore point")
    rev = row["revision"]
    layouts = directory(base / "layouts")
    prior = layout(read(layouts / f"{rev - 1:08d}.json"))
    require(fingerprint(prior) == row["previous"] and
            fingerprint(updated(prior, row["change"])) == row["result"], "snapshot verification failed")
    if committed:
        require(fingerprint(read(layouts / f"{rev:08d}.json")) == row["result"],
                "change was not committed")
    return row


def apply(base, plan, approval):
    report, transaction = plan
    require(transaction and approval and report["digest"] == approval,
            "missing, conflicting or stale approval. Preview again")
    point, after = transaction
    path = directory(base / "restore-points", True) / (approval + ".json")
    try:
        publish(path, point)
    except FileExistsError:
        pass  # Retry after interruption before the atomic layout append.
    require(verify_point(base, approval, committed=False) == point, "snapshot mismatch")
    rev, spec = current(base)
    require(rev == report["revision"] and fingerprint(spec) == point["previous"], "layout changed")
    result = configure(SimpleNamespace(command="revise", space=base.name, revision=rev), after)
    return dict(result, restore_point=approval)


def points(base):
    folder = base / "restore-points"
    rows = []
    if folder.exists() or folder.is_symlink():
        for path in sorted(directory(folder).glob("*.json")):
            try:
                point = verify_point(base, path.stem)
                rows.append({"point": path.stem, "revision": point["revision"],
                             "workflow": point["change"]["workflow"], "setting": point["change"]["setting"]})
            except (OSError, ValueError, TypeError, KeyError):
                rows.append({"point": path.stem, "blocked": "uncommitted or damaged snapshot"})
    return sorted(rows, key=lambda row: row.get("revision", 0), reverse=True)


def restore(base, token):
    point = verify_point(base, token)
    _, spec = current(base)
    change = point["change"]
    name = change["workflow"]
    require(name in spec["workflows"] and knowledge.context(spec, name) == point["context"],
            "workflow ownership or purpose changed")
    flow = spec["workflows"][name]
    require(local(flow, change) == change["value"], "setting changed since adoption")
    if change["setting"] == "binding" and point["before"] is None:
        prior = read(directory(base / "layouts") / f'{point["revision"] - 1:08d}.json')
        require(prior["specialists"][change["role"]] == spec["specialists"][change["role"]],
                "shared binding changed since adoption")
    return preview(base, dict(change, value=point["before"]), restoring=token)
