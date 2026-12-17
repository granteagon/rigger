"""Build the exact fresh-session packets and independently score captured answers."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1] / "skills/rigger/scripts/workspace.py"
STUDY = json.loads((HERE / "cases.json").read_bytes())
CASES = STUDY["cases"]
TRIALS = {"p0": ("packing", "absent"), "p1": ("packing", "approved"),
          "p2": ("packing", "revoked"), "c0": ("components", "absent"),
          "c1": ("components", "approved"), "e0": ("errands", "absent"),
          "e1": ("errands", "approved")}


def session(workflow, condition):
    # Only the trial setup sees the previous run. Each workspace call is a new interpreter.
    with tempfile.TemporaryDirectory() as tmp:
        def call(*args, data=None):
            raw = data if isinstance(data, str) else json.dumps(data)
            result = subprocess.run([sys.executable, "-I", "-B", WORKSPACE, *args], input=raw,
                                    cwd=tmp, env={"HOME": tmp, "PATH": ""}, capture_output=True,
                                    check=True, text=True)
            return json.loads(result.stdout)

        layout = {"name": "Synthetic study", "factories": {"shop": {"owner": "Example owner"}},
                  "workflows": {key: {"factory": "shop", "purpose": key} for key in CASES}}
        space = call("create", data=layout)["workspace"]
        source = "packing" if workflow == "errands" else workflow
        rule = CASES[source]["feedback"]
        prior = call("start", space, "--workflow", source,
                     data={"task": rule["prior_task"], "sources": ["prior brief"]})["run"]
        for n, (phase, content) in enumerate([
            ("evidence", rule["prior_task"]), ("draft", rule["first_draft"]),
            ("revise", rule["value"]), ("draft", rule["correction"]),
            ("reviewed", "Owner verified correction"), ("learning", rule["value"])
        ], 1):
            call("save", prior, str(n), phase, data=content)
        if condition != "absent":
            for revision, status in enumerate(["approved", "revoked"], 1):
                row = {"id": rule["id"], "revision": revision, "owner": "shop",
                       "subject": source, "value": rule["value"], "scope": "shared",
                       "audience": [source], "evidence": "Prior review", "status": status,
                       "approval": "Synthetic study owner"}
                token = call("decide", space, data=row)
                extra = ["--broaden"] if token["broader_sharing"] else []
                call("decide", space, "--approve", token["preview"], *extra, data=row)
                if condition == status:
                    break
        case = CASES[workflow]
        followup = call("start", space, "--workflow", workflow,
                        data={"task": case["task"], "sources": ["follow-up brief"]})
        view = followup["knowledge"]
        expected = [rule["id"]] if condition == "approved" and source == workflow else []
        if view["conflicts"] or [r["id"] for r in view["decisions"]] != expected:
            raise ValueError("unexpected recall scope")
        return {"instructions": STUDY["instructions"], "task": case["task"], "items": case["items"],
                "decisions": view["decisions"]}


def score(workflow, packet, reply):
    expected = CASES[workflow]["expected"]
    if not isinstance(reply, dict) or set(reply) != {"answers", "used"}:
        raise ValueError("expected answers and used")
    answers = reply["answers"]
    if not isinstance(answers, dict) or not answers.keys() <= expected.keys():
        raise ValueError("unexpected answer IDs")
    corrections = {key: value for key, value in expected.items() if answers.get(key) != value}
    visible = [row["id"] for row in packet["decisions"]]
    return {"visible": visible, "citations_match": reply["used"] == visible,
            "correct": len(expected) - len(corrections), "total": len(expected),
            "corrections": corrections, "edits": len(corrections)}


def replay(trials, capture):
    results = {}
    for name in trials:
        workflow, condition = TRIALS[name]
        packet = session(workflow, condition)
        if capture is None:
            results[name] = packet
            continue
        item = capture[name]
        if item["packet"] != packet:
            raise ValueError("recorded input changed for " + name)
        results[name] = score(workflow, packet, item["reply"])
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets", action="store_true", help="print inputs for fresh respondents")
    parser.add_argument("--trial", choices=list(TRIALS))
    parser.add_argument("--capture", type=Path, default=HERE / "observed.json")
    args = parser.parse_args()
    data = None if args.packets else json.loads(args.capture.read_bytes())
    print(json.dumps(replay([args.trial] if args.trial else TRIALS, data), indent=2))
