"""Board decisions ship with Core. Portable data cannot award itself a level."""
from datetime import date
import json
from pathlib import Path
import re

from blueprint import fingerprint, unique, version
from task import require, text
from workspace import fields, identifier

REGISTER = Path(__file__).resolve().parents[1] / "reviews.json"
LEVELS = ("Example", "Experimental", "Validated", "Proven", "Deprecated")
VERIFIED = ("Validated", "Proven")
SEATS = ("domain", "product", "qa", "usability")
CRITERIA = ("domain expertise", "completeness", "output quality", "independent verification",
            "failure handling", "portability", "continuous improvement")


def validate_record(row):
    required = ["version", "fingerprint", "level", "maintainer", "reviewed", "evidence",
                "limitation", "next_test", "board"]
    fields(row, required, ["practice", "trial", "transfer", "retirement"])
    require(all(text(row[k]) for k in required[:-1]) and row["level"] in LEVELS,
            "incomplete Board decision")
    version(row["version"])
    require(date.fromisoformat(row["reviewed"]).isoformat() == row["reviewed"]
            and re.fullmatch("[0-9a-f]{64}", row["fingerprint"]), "invalid review identity")
    fields(row["board"], SEATS)
    require(all(v in LEVELS for v in row["board"].values()), "missing independent recommendation")
    level = row["level"]
    allowed = {"Experimental": {"practice"}, "Validated": {"practice", "trial"},
               "Proven": {"practice", "trial", "transfer"}, "Deprecated": {"retirement"}}
    require(row.keys() - set(required) == allowed.get(level, set()), "evidence does not match level")
    if level == "Deprecated":
        require(text(row.get("retirement")), "give retirement reason and migration advice")
    if level in ("Experimental", *VERIFIED):
        require(text(row.get("practice")), "document the real workflow")
    if level in VERIFIED:
        trial = row.get("trial")
        fields(trial, ["project", "baseline", "outcome", "change", "rerun", "reference"])
        require(all(map(text, trial.values())), "document real use and refinement")
    if level == "Proven":
        transfer = row.get("transfer")
        fields(transfer, ["project", "independent_team", "outcome", "reference"])
        require(all(map(text, transfer.values())) and transfer["project"] != trial["project"]
                and transfer["reference"] != trial["reference"], "document independent transfer")


def register():
    require(not REGISTER.is_symlink(), "unexpected review link")
    records = json.loads(REGISTER.read_bytes(), object_pairs_hook=unique)
    require(isinstance(records, dict) and all(map(identifier, records)), "invalid review register")
    for row in records.values():
        validate_record(row)
    return records


def decision(bundle, records=None):
    plan = bundle["manifest"]
    row = (records if records is not None else register()).get(plan["id"])
    if not row or row["version"] != plan["version"] or row["fingerprint"] != fingerprint(bundle):
        return {"level": "Unreviewed", "verified": False,
                "limitation": "No Board decision matches this exact copy."}
    return dict(row, verified=row["level"] in VERIFIED)


def packet(bundle):
    plan = bundle["manifest"]
    return {"id": plan["id"], "version": plan["version"], "fingerprint": fingerprint(bundle),
            "purpose": plan["workflow"]["purpose"], "seats": SEATS, "criteria": CRITERIA,
            "compare": ["same input", "expected artifact", "failure case", "usual workflow",
                        "Blueprint result", "independent verdict", "limitations", "next test"],
            "authority": "advice-only"}
