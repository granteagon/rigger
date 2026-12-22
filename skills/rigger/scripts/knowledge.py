"""Private decision journal. Only reviewed projections leave the owner context."""
import hashlib
import json
import re

from task import ID, directory, read, publish, require, text

REQUIRED = {"id", "revision", "owner", "subject", "value", "scope", "audience",
            "evidence", "status", "approval"}
PUBLIC = ("id", "revision", "subject", "value", "owner", "scope")
PENDING_APPROVAL = "Pending owner review — preview only"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def decision_id(value):
    return text(value) and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value)


def journal(base):
    path = base / "decisions"
    latest = {}
    if not path.exists() and not path.is_symlink():
        return latest, 0
    files = sorted(directory(path).glob("*.json"))
    for index, file in enumerate(files, 1):
        require(file.name == f"{index:08d}.json", "missing decision history")
        event = read(file)
        require(isinstance(event, dict) and isinstance(event.get("record"), dict)
                and event.get("workspace") == base.name, "invalid decision journal")
        token = event.pop("digest", None)
        require(token == digest(event), "decision record changed")
        row = event["record"]
        old = latest.get(row["id"])
        require(row["revision"] == (old["record"]["revision"] + 1 if old else 1),
                "inconsistent decision revisions")
        latest[row["id"]] = event
    return latest, len(files)


def context(spec, workflow):
    flow = spec["workflows"][workflow]
    factory = flow["factory"]
    return digest([factory, spec["factories"][factory], flow["purpose"]])


def prepare(base, layout, spec, row):
    """Validate one candidate against one journal snapshot, without publishing it."""
    require(isinstance(row, dict) and REQUIRED <= row.keys() <= REQUIRED | {"rationale"},
            "missing or unexpected decision fields")
    require(all(text(row[k]) for k in row.keys() - {"revision", "audience"})
            and all(decision_id(row[k]) for k in ("id", "owner", "subject")),
            "invalid decision fields")
    require(row["owner"] in spec["factories"] and row["status"] in ("approved", "revoked")
            and row["scope"] in ("discipline", "shared"), "unknown owner, scope or status")
    audience = row["audience"]
    require(isinstance(audience, list) and audience and all(map(decision_id, audience))
            and len(audience) == len(set(audience)) and set(audience) <= spec["workflows"].keys(),
            "name the individual reader workflows")
    owner = spec["factories"][row["owner"]]
    if row["scope"] == "discipline" and row["status"] == "approved":
        group = owner.get("discipline")
        require(group and all(spec["factories"][spec["workflows"][name]["factory"]].get("discipline")
                              == group for name in audience), "outside the owner's discipline")
    latest, count = journal(base)
    previous = latest.get(row["id"])
    old = previous["record"] if previous else None
    require(type(row["revision"]) is int and row["revision"] == (old["revision"] + 1 if old else 1),
            "stale decision revision")
    if old:
        require(all(old[k] == row[k] for k in ("subject", "owner")), "owner or subject changed")
    if row["status"] == "revoked":
        require(old and old["status"] == "approved" and
                all(old[k] == row[k] for k in ("scope", "audience", "value")),
                "revoke the current decision without changing it")
    readers = {name: context(spec, name) for name in audience}
    wider = row["status"] == "approved" and (
        (row["scope"] == "shared" and (not old or old["scope"] != "shared"))
        or (previous is not None and (old["status"] == "revoked" or
            any(previous["readers"].get(name) != stamp for name, stamp in readers.items()))))
    event = {"workspace": base.name, "layout": layout, "record": row, "readers": readers,
             "authority": digest(owner), "broader_sharing": wider}
    return latest, count, event


def decide(base, layout, spec, row, approve, broaden):
    latest, count, event = prepare(base, layout, spec, row)
    wider = event["broader_sharing"]
    # Competing decisions can alter the proposed reader view without changing this ID.
    peers = {key: other["record"]["revision"] for key, other in latest.items()
             if key != row["id"] and other["record"]["subject"] == row["subject"]}
    token = digest([event, peers]) if peers else digest(event)
    if approve is None:
        return {"preview": token, "broader_sharing": wider, "audience": row["audience"],
                "status": row["status"], "revision": row["revision"]}
    require(row["approval"].strip() != PENDING_APPROVAL, "replace pending review with owner approval")
    require(approve == token, "approval differs from the preview")
    require(not wider or broaden, "broader sharing needs explicit authorization")
    path = directory(base / "decisions", True)
    publish(path / f"{count + 1:08d}.json", dict(event, digest=digest(event)))
    return {"id": row["id"], "revision": row["revision"], "status": row["status"]}


def recall(spec, latest, workflow):
    require(workflow in spec["workflows"], "unknown reader")
    matches = {}
    for event in latest.values():
        row = event["record"]
        if (row["status"] != "approved" or workflow not in row["audience"]
                or event["readers"][workflow] != context(spec, workflow)
                or event["authority"] != digest(spec["factories"].get(row["owner"]))):
            continue
        matches.setdefault(row["subject"], []).append({k: row[k] for k in PUBLIC})
    decisions, conflicts = [], []
    for subject, rows in matches.items():
        if len({row["value"] for row in rows}) > 1:
            conflicts.append(subject)
        else:
            decisions.extend(rows)
    return {"decisions": decisions, "conflicts": conflicts}


def dependencies(view):
    return {row["id"]: row["revision"] for row in view["decisions"]}


def changes(start, view):
    current = dependencies(view)
    prior = start.get("decisions", {})
    return sorted(key for key in prior.keys() | current.keys() if prior.get(key) != current.get(key))


def impact(base, spec, latest, decision):
    """Private owner report. Never return a task brief or private source."""
    require(decision in latest, "unknown decision")
    affected = []
    for folder in sorted(directory(base / "runs").iterdir()):
        require(re.fullmatch(ID, folder.name), "unexpected run")
        start = read(directory(folder) / "00000000.json")
        if decision not in start.get("decisions", {}):
            continue
        name = start["selection"]["workflow"]
        if decision in changes(start, recall(spec, latest, name)):
            affected.append({"run": start["run"], "workflow": name,
                             "used_revision": start["decisions"][decision]})
    return {"id": decision, "recheck": affected}
