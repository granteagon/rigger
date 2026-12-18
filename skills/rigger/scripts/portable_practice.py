"""Construct the outgoing bundle exclusively from separately reviewed public fields."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata

from blueprint import CORE, fingerprint, portable
from contribute import ACTIONS
import exchange
from practices import choose
from task import require, text
from transfer import comparison_check
from workspace import fields


def strings_in(value, include_keys=False):
    if isinstance(value, str):
        yield unicodedata.normalize("NFKC", value).casefold().strip()
    elif isinstance(value, dict):
        for key, item in value.items():
            if include_keys:
                yield from strings_in(key)
            yield from strings_in(item, include_keys)
    elif isinstance(value, list):
        for item in value:
            yield from strings_in(item, include_keys)


def screen(histories, view, outgoing):
    # Catch exact copies of private fields, including a phrase embedded in public prose.
    # Pattern checks cannot replace an owner reading the entire proposed contribution.
    private = set()
    for key, records in histories.items():
        pin = records[0]["selection"]
        private.update(key.split("/"))
        private.update(strings_in([pin["owner"], pin["purpose"], pin.get("voice"),
                                   pin["specialists"], pin["resources"], pin["handoffs"]]))
        for row in records:
            private.update(strings_in(row["content"]))
    for decision in view["decisions"]:
        private.update(strings_in([decision["id"], decision["value"]]))
    payload = "\n".join(strings_in(outgoing, include_keys=True))
    # A short case number can be copied out of a much longer task description.
    identifiers = {word for value in private for word in re.findall(r"\b[\w-]{6,}\b", value)
                   if any(c.isdigit() for c in word) and any(c.isalpha() for c in word)}
    require(not any(value in payload for value in identifiers)
            and not any(len(value) >= 8 and value in payload for value in private),
            "possible copied donor material. Replace it with invented public wording")
    portable(outgoing)
    require(not ACTIONS.search(json.dumps(outgoing, ensure_ascii=False)), "remove action instructions")


def package(wording, data):
    fields(data, ["id", "workflow", "sources", "example", "credit", "fixture"], ["optional"])
    fields(data["credit"], ["author", "origin", "terms"])
    fixture = data["fixture"]
    fields(fixture, ["synthetic", "records", "rule", "expected", "needs_permission"],
           ["metric", "limit", "window_days", "as_of", "forecast", "max_age_minutes"])
    key, version = data["id"], "1.0.0"
    plan = {"schema": 1, "id": key, "version": version, "visibility": "private",
            "core": {"min": CORE["version"].split("-")[0], "before": "2.0.0"},
            "contract": CORE["factory_contract"], "required": [wording["capability"]],
            "optional": data.get("optional", []), "sources": data["sources"],
            "workflow": {"id": data["workflow"], "purpose": wording["trigger"]},
            "learning": wording["limits"], "examples": [data["example"]],
            "verification": [wording["technique"], wording["verification"], wording["failure_case"]]}
    bundle = {"manifest": plan,
              "fixture": dict(fixture, schema=1, blueprint=key, version=version,
                              authority="draft-only", sources=list(data["sources"])),
              "credit": dict(data["credit"], blueprint=key, version=version)}
    check = comparison_check(fixture)
    if check not in plan["verification"]:
        plan["verification"].append(check)
    exchange.check(bundle)
    require(len(exchange.wire(bundle)) <= exchange.LIMIT, "bundle exceeds the recipient limit")
    return bundle


def clean_check(bundle, fresh):
    # Only data destined for public review can cross the process boundary.
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run([sys.executable, "-I", "-B", Path(__file__).with_name("transfer.py")],
                              cwd=tmp, env={"HOME": tmp, "PATH": "", "TMPDIR": tmp},
                              input=exchange.wire({"bundle": bundle, "fresh": fresh}),
                              capture_output=True, timeout=30)
        require(proc.returncode == 0 and not (Path(tmp) / ".rigger").exists(),
                "clean verification failed. Check the contribution, fresh items, expected results and counterexample")
        return json.loads(proc.stdout)


def export(base, name, packet, approval):
    fields(packet, ["choice", "selection", "package", "fresh", "review"])
    selected, histories, view = choose(base, name, packet["choice"])
    require(selected["selection"] == packet["selection"], "reselect the current wording")
    review = packet["review"]
    fields(review, ["audience", "privacy", "redistribution", "independent", "data_only", "matches_check"])
    require(text(review["audience"]), "name the intended audience")
    holds = [reason for key, reason in (
        ("privacy", "Resolve privacy and redaction concerns."),
        ("redistribution", "Confirm attribution, redistribution terms and notices."),
        ("independent", "Remove dependencies on private context."),
        ("data_only", "Review separate code licenses or propose new behavior in Core."),
        ("matches_check", "Verify that the synthetic comparison tests the selected technique."))
             if review[key] is not True]
    data = packet["package"]
    credit = data.get("credit", {})
    if any(not text(credit.get(key)) or re.search(r"(?i)\b(tbd|unknown|pending|placeholder|example contributor|example only|replace with)\b",
                                                  credit[key]) for key in ("author", "origin", "terms")):
        holds.append("Supply genuine public attribution, origin and terms.")
    if holds:
        require(approval is None, "resolve all review holds before exporting")
        return {"unresolved": holds, "review_required": True}
    screen(histories, view, [selected["wording"], data, packet["fresh"]])
    bundle = package(selected["wording"], data)
    proof = clean_check(bundle, packet["fresh"])
    digest = fingerprint(["practice-export", packet, hashlib.sha256(exchange.wire(bundle)).hexdigest(), proof])
    if approval is None:
        return {"diff": exchange.diff(None, bundle), "audience": review["audience"], "digest": digest,
                "review_required": True, "clean_check": proof, "unresolved": [],
                "capability_match": "Verify the recipient's local skill against each public capability ID.",
                "limitations": "Synthetic comparison only. Review the full diff, rights and privacy before approval."}
    require(approval == digest, "stale or different export preview")
    # Recheck current authority after the disposable comparison, immediately before emission.
    choose(base, name, packet["choice"])
    return bundle
