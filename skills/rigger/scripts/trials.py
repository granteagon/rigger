"""Bounded, deterministic rehearsals. Never load or invoke candidate code."""
import json

from blueprint import fingerprint, portable, unique
from diagnosis import reader_spec, review
from examples import rehearse
from inspection import run_view
import knowledge
from setup import ROOT, manifest
from task import require, text
from workspace import current, fields
import workflow_edits as edits


def rewrite(profile, content):
    require(text(content) and len(content) <= 2000, "supply a short synthetic draft")
    if profile == {}:
        return content
    fields(profile, ["find", "replace"])
    require(all(text(v) and len(v) <= 100 for v in profile.values()), "invalid offline wording rule")
    result = content.replace(profile["find"], profile["replace"])
    require(len(result) <= 4000, "rehearsal output too long")
    return result


def skill_pair(finding, selected, catalog):
    original, target = finding["binding"], selected["id"]
    profiles = []
    for key in (original, target):
        skill = catalog.get("skills", {}).get(key)
        if (not skill or skill["role"] != finding["role"] or finding["check"] not in skill["checks"]
                or "rehearsal" not in skill or set(skill.get("requires", [])) - set(catalog.get("capabilities", []))):
            return None
        profiles.append(skill["rehearsal"])
    change = {"workflow": finding["workflow"], "setting": "binding", "role": finding["role"], "value": target}

    def pair(case):
        require(text(case["expected"]), "supply the reviewer-corrected wording")
        return [rewrite(profile, case["input"]) for profile in profiles]

    return change, pair, "Literal wording rules from the approved catalog. No live model was sampled."


def blueprint_pair(finding, selected, spec):
    # Model review of an existing shortlist using an installed starter's numeric check.
    name, key = finding["workflow"], selected["id"]
    flow = spec["workflows"][name]
    plan = manifest(key)
    path = ROOT / "fixtures" / (key + ".json")
    if (not path.is_file() or path.is_symlink() or "review_blueprint" in flow
            or flow["factory"] in spec.get("blueprints", {})):
        return None
    fixture = json.loads(path.read_bytes(), object_pairs_hook=unique)
    if fixture["rule"] not in ("at-most", "at-least") or "forecast" in fixture:
        return None
    rehearse(plan, fixture)
    guide = {k: plan[k] for k in ("id", "version", "required", "verification")}
    guide.update(check=finding["check"], rule=fixture["rule"], limit=fixture["limit"], metric=fixture["metric"])
    change = {"workflow": name, "setting": "review_blueprint", "value": guide}

    def pair(case):
        record = case["input"]
        fields(record, ["metric", "value", "draft"])
        require(record["metric"] == guide["metric"] and type(record["value"]) is int
                and record["draft"] in ("include", "hold") and case["expected"] in ("include", "hold"),
                "match the installed metric and supply a draft and reviewed disposition")
        passes = (record["value"] <= guide["limit"] if guide["rule"] == "at-most"
                  else record["value"] >= guide["limit"])
        return [record["draft"], record["draft"] if passes else "hold"]

    return change, pair, "Compare the supplied draft with the installed Blueprint check. Adoption adds only that review."


def measure(check, output, expected):
    passed = output == expected
    return {"output": output, "failed_checks": [] if passed else [check],
            "reviewer_correction": None if passed else expected}


def compare(fixture, check, pair):
    fields(fixture, ["synthetic", "permitted", "original", "fresh", "control"])
    require(fixture["synthetic"] is True and fixture["permitted"] is True, "use an approved synthetic fixture")
    portable(fixture)
    seen, observations = set(), {}
    for key in ("original", "fresh", "control"):
        case = fixture[key]
        fields(case, ["input", "expected"])
        token = fingerprint(case["input"])
        require(token not in seen, "use distinct inputs for the fresh case and unrelated control")
        seen.add(token)
        before, after = pair(case)
        observations[key] = {"input": case["input"], "baseline": measure(check, before, case["expected"]),
                             "candidate": measure(check, after, case["expected"])}
    missed = {side: [key for key, row in observations.items() if row[side]["failed_checks"]]
              for side in ("baseline", "candidate")}
    if set(missed["candidate"]) - set(missed["baseline"]):
        verdict = "regression"
    elif not missed["candidate"] and set(missed["baseline"]) == {"original", "fresh"}:
        verdict = "improved"
    else:
        verdict = "inconclusive"
    return {"cases": observations, "corrections_needed": {k: len(v) for k, v in missed.items()}}, verdict


def trial(base, packet, confirmed, approval, *, reader=None):
    require(reader is None or approval is None, "restricted review is read-only")
    fields(packet, ["selection", "finding", "candidate", "fixture"])
    report = review(base, packet["selection"], confirmed, reader=reader)
    item = next((x for x in report["findings"] if x["finding"] == packet["finding"]), None)
    require(item, "finding unavailable, dismissed or changed")
    candidate = next((c for c in item.get("candidates", []) if c["id"] == packet["candidate"]), None)
    require(candidate, "choose a matching candidate from the reviewed catalog")
    check = item["check"]
    result = {"finding": item["finding"], "candidate": candidate, "check": check,
              "prediction": f"Pass {check} on the original and fresh cases without changing a correct control.",
              "stop": "Do not adopt after a regression, inconclusive result or unavailable rehearsal.",
              "effort": "Count cases needing correction. Time and cost are unknown."}
    rev, spec = current(base)
    require(rev == report["revision"], "workspace changed")
    pair = None
    if candidate["missing"]:
        result["blocked"] = "Missing required capabilities."
    elif candidate["kind"] == "skill":
        pair = skill_pair(item, candidate, packet["selection"]["catalog"])
    else:
        pair = blueprint_pair(item, candidate, reader_spec(spec, reader))
    if not pair:
        require(not approval, "safe rehearsal unavailable")
        result.setdefault("blocked", "No compatible offline rehearsal for this baseline and candidate.")
        return result
    change, compare_pair, result["method"] = pair
    measured, judgment = compare(packet["fixture"], check, compare_pair)
    result.update(measured=measured, judgment=judgment)
    if judgment != "improved":
        require(not approval, "trial did not improve both cases safely")
        return result
    if reader is not None:
        return result
    prediction = {"check": check, "candidate": candidate["id"], "version": candidate["version"],
                  "evidence": fingerprint([confirmed, packet, result])}
    plan = edits.preview(base, change, trial=prediction)
    require(plan[0]["revision"] == rev, "workspace changed during trial")
    if approval:
        return edits.apply(base, plan, approval)
    return dict(result, adoption=plan[0])


def followup(base, packet):
    fields(packet, ["point", "run", "workflow"])
    point = edits.verify_point(base, packet["point"])
    trial, change = point["trial"], point["change"]
    name = packet["workflow"]
    require(trial and name == change["workflow"], "choose the trial workflow")
    _, spec = current(base)
    require(knowledge.context(spec, name) == point["context"], "reader changed")
    view = knowledge.recall(spec, knowledge.journal(base)[0], name)
    row = run_view(base, packet["run"], name, spec, view)
    require(row["layout"] >= point["revision"], "select a run after adoption")
    if change["setting"] == "binding":
        require(row["available_skills"].get(change["role"]) == change["value"], "different skill binding")
    else:
        require(row["review_blueprint"] == change["value"], "different Blueprint check")
    obs = next((o for o in row["observations"] if o["check"] == trial["check"]
                and ("role" not in change or o.get("role") == change["role"])), None)
    outcome = "inconclusive"
    if (obs and not row["source_gaps"] and not view["conflicts"]
            and all(o["result"] in ("pass", "fail") for o in row["observations"])
            and (row["outcome"] != "held" or trial["check"] in row["holds"])):
        outcome = {"pass": "met", "fail": "regression"}[obs["result"]]
    result = {"run": packet["run"], "check": trial["check"], "prediction": "pass", "outcome": outcome}
    if outcome == "regression":
        result["restore_point"] = packet["point"]
    return result
