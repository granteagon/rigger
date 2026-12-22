"""Classify current assessments without deciding, approving or dispatching work."""
from collections import Counter
from copy import deepcopy

from task import require, text
from workspace import fields, identifier, mapping, strings


def validate_result(result):
    fields(result, ["position", "recommendation", "evidence", "uncertainty"],
           ["conditions", "objections"])
    require(identifier(result["position"]), "expected a decision option ID")
    require(text(result["recommendation"]) and text(result["uncertainty"]),
            "state the recommendation and remaining uncertainty")
    require(result["evidence"] and strings(result["evidence"]), "missing assessment evidence")
    require(strings(result.get("objections", [])), "invalid unresolved objections")
    for condition in mapping(result.get("conditions", {})).values():
        fields(condition, ["value", "verifier"])
        require(all(map(text, condition.values())), "state the required value and verifier")


def reconcile(jobs):
    """Compare attributable submissions for one decision on applicable inputs.

    The caller checks revisions and supplies observed worker IDs and isolation.
    The foreman aligns option and condition IDs across reviewers. An objection
    here is material and unresolved. Earlier rounds remain in the run history.
    """
    assessments, positions, conditions, objections = {}, {}, {}, {}
    for name, row in sorted(mapping(jobs).items()):
        require(isinstance(row, dict) and text(row.get("status")), "missing job status")
        require(all(isinstance(row.get(key, False), bool) for key in ("advisory", "independent")),
                "invalid review flag")
        if row["status"] != "returned":
            pending = row.get("pending_review")
            if pending:
                validate_result(pending)
                if pending.get("objections"):
                    objections[name] = list(pending["objections"])
            continue

        worker, isolated, result = row.get("worker"), row.get("isolated"), row.get("result")
        require(text(worker) and worker == worker.strip() and isinstance(isolated, bool),
                "missing contributor or isolation evidence")
        validate_result(result)
        # Even a non-isolated contribution can raise a material objection.
        assessments[name] = dict(worker=worker, isolated=isolated, result=deepcopy(result))
        positions.setdefault(result["position"], []).append(name)
        for subject, condition in result.get("conditions", {}).items():
            conditions.setdefault(subject, {})[name] = condition.copy()
        if result.get("objections"):
            objections[name] = list(result["objections"])

    counts = Counter(item["worker"] for item in assessments.values())
    independent = {item["worker"] for item in assessments.values() if item["isolated"]}
    # Separate host workers can represent the same specialist on different
    # jobs. Standalone assessments may identify contributors by worker alone.
    specialists = {name: jobs[name].get("specialist", item["worker"])
                   for name, item in assessments.items()}
    reviewers = {specialists[name] for name, item in assessments.items() if item["isolated"]}
    assignments = Counter(specialists.values())
    missing = []
    for name, row in sorted(jobs.items()):
        if row.get("advisory") and not row.get("pending_review"):
            continue
        if name not in assessments:
            missing.append(name)
        elif row.get("independent") and (not row["isolated"] or counts[row["worker"]] > 1
                                         or assignments[specialists[name]] > 1):
            # A required blind reviewer may not also perform another job.
            missing.append(name)

    conflicts = sorted(subject for subject, terms in conditions.items()
                       if len({term["value"] for term in terms.values()}) > 1)
    if missing or len(independent) < 2 or len(reviewers) < 2:
        finding = "insufficient-participation"
    elif len(positions) > 1 or conflicts or objections:
        finding = "unresolved-disagreement"
    elif conditions:
        finding = "conditional-agreement"
    else:
        finding = "agreement"
    return dict(finding=finding, missing=missing, independent_workers=sorted(independent),
                positions=positions, conditions=conditions, conflicts=conflicts,
                objections=objections, assessments=assessments)
