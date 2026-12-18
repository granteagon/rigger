"""Compare revision-specific test results with a supported client's response contract."""
from task import require, text
from workspace import fields, identifier, strings

CHECK = "Check the candidate response against the supported mobile contract before recommending release."


def evidence(project, revision, test):
    if test is None:
        return f"Missing {project} tests for {revision}."
    fields(test, ["revision", "result"])
    require(identifier(test["revision"]) and test["result"] in ("passed", "failed"), "invalid test result")
    if test["revision"] != revision:
        return f'{project} tests cover {test["revision"]}, not {revision}.'
    if test["result"] != "passed":
        return f"{project} tests failed on {revision}."
    return None


def review(row, check=True):
    fields(row, ["item", "endpoint", "api", "mobile", "tests", "fix"])
    api, mobile, fix, tests = (row[k] for k in ("api", "mobile", "fix", "tests"))
    fields(api, ["revision", "before", "after"])
    fields(mobile, ["revision", "required", "impact"])
    fields(fix, ["revision", "summary"])
    fields(tests, [], ["api", "mobile", "fix"])
    require(all(identifier(v["revision"]) for v in (api, mobile, fix))
            and all(text(v) for v in (row["endpoint"], mobile["impact"], fix["summary"]))
            and all(strings(names) and all(map(identifier, names))
                    for names in (api["before"], api["after"], mobile["required"]))
            and mobile["required"] and set(mobile["required"]) <= set(api["before"]),
            "expected a supported mobile contract and a known prior response")
    reasons = {}
    gaps = [evidence(name, project["revision"], tests.get(name))
            for name, project in (("api", api), ("mobile", mobile))]
    problems = [gap for gap in gaps if gap]
    fix_gap = evidence("fix", fix["revision"], tests.get("fix"))
    if fix_gap:
        reasons["independent-fix"] = fix_gap
    handoffs = []
    if check:
        missing = sorted(set(mobile["required"]) - set(api["after"]))
        repro = {"endpoint": row["endpoint"], "api_revision": api["revision"],
                 "client_revision": mobile["revision"], "required": mobile["required"],
                 "response_fields": api["after"]}
        answer = {"from": "API owner", "to": "Release reviewer", "missing_fields": missing,
                  "check": "Read the candidate response with the supported mobile decoder.",
                  "compatible": not missing}
        if missing:
            names = ", ".join(missing)
            problems.append(f'Missing {names}. {mobile["impact"]}')
            answer.update(proposed_fix=f"Keep {names} until supported clients migrate.",
                          rollback=f"Restore the prior response if the mobile decoder cannot read {names}.")
        handoffs = [{"from": "Triage", "to": "API owner", "reproduction": repro}, answer]
    if problems:
        reasons["api-change"] = " ".join(problems)
    draft = [{"change": row["item"], "revision": api["revision"],
              "decision": "hold" if problems else "eligible for review"},
             {"change": fix["summary"], "revision": fix["revision"],
              "decision": "hold" if fix_gap else "eligible for review"}]
    return {"item": row["item"], "draft": draft, "tests": tests, "previous_fields": api["before"],
            "candidate_fields": api["after"], "supported_contract": mobile,
            "handoffs": handoffs, "held": list(reasons), "hold_reasons": reasons}


def rehearsal(data):
    rows = data["records"]
    require(len(rows) >= 3, "include a second change and a compatible case")
    first, later, *others = [review(row) for row in rows]
    require([case["held"] for case in [first, later, *others]] == data["expected"], "unexpected release holds")
    later["without_check"] = review(rows[1], check=False)
    return {"first": first, "simulated_approval": CHECK, "later": later, "other_cases": others,
            "human_decision": "The maintainer decides whether to merge and deploy each change."}


def contrast(result):
    later = result["later"]
    before, after = later["without_check"]["draft"][0]["decision"], later["draft"][0]["decision"]
    require(before == "eligible for review" and after == "hold"
            and any(case["draft"][0]["decision"] == "eligible for review" for case in result["other_cases"]),
            "show a breaking change and an eligible compatible change")
    return before, after
