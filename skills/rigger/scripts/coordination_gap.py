"""Connect one recorded capability gap to an owner-reviewed workspace change."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import fingerprint, unique
from coordination import check_scope, replay
from coordination_store import load
import retrospective
from task import require, text
from workspace import fields, space_path

CHANGES = ("skill", "workflow", "factory", "discipline")
ADVICE = ("availability", "access", "evidence", "new-skill")


def preview(run, job, packet):
    fields(packet, ["diagnosis", "evidence", "reuse", "cost"], ["proposal"])
    kind = packet["diagnosis"]
    require(kind in CHANGES + ADVICE and all(text(packet[k]) for k in ("evidence", "reuse", "cost")),
            "explain the gap, existing alternatives and cost")
    brief, events = load(run)
    check_scope(brief)
    state = replay(brief, events)
    row = state["jobs"].get(job)
    require(row and row["status"] in ("blocked", "declined", "unavailable"),
            "select an unmet contribution")
    report = {"job": job, "capability": row["capability"], "impact": row["why"],
              "status": row["status"], "reason": row.get("reason"), "revision": state["revision"],
              "diagnosis": kind, "evidence": packet["evidence"], "reuse": packet["reuse"],
              "cost": packet["cost"], "ready": state["ready"]}
    if "proposal" not in packet:
        return report, None
    require(kind in CHANGES and "workspace" in brief, "recommendation only for this gap")
    # A shortage of independent reviewers or a user's restriction is not
    # evidence that the organization lacks a method.
    plan = brief["plan"]
    require(row["status"] == "blocked" and not plan.get("solo") and not row.get("requested")
            and plan.get("only") != []
            and not any(row["capability"] in skills for skills in plan["specialists"].values())
            and not any(row["capability"] in skills for skills in state["roster"].values())
            and not any(state["jobs"][dep]["status"] == "blocked" for dep in row["after"]),
            "address the existing contributor, scope or prerequisite first")
    binding = brief["workspace"]
    base = space_path(binding["space"])
    change, after = retrospective.preview(base, packet["proposal"])
    require(change["suggestion"] in (None, kind), "observations suggest a different remedy")
    if change["suggestion"]:
        focus = packet["proposal"]["focus"]
        require(all(c["workflow"] == binding["workflow"] for c in change["citations"]
                    if c["practice"] == focus), "different workflow from the selected review")
        require(change["revision"] == binding["layout"], "workspace layout changed")
    report["change"] = change
    # Never expose the inner approval token. The owner's preview also covers
    # this run, job, observed inputs, alternatives, cost and current evidence.
    token = change.pop("digest", None)
    if after is None:
        return report, None
    report["digest"] = fingerprint([run, job, brief, events, packet, token])
    return report, token


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["preview", "decline", "apply"])
    parser.add_argument("run")
    parser.add_argument("job")
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    raw = sys.stdin.buffer.read(65537)
    require(len(raw) <= 65536, "proposal too large")
    packet = json.loads(raw.decode(), object_pairs_hook=unique)
    report, token = preview(args.run, args.job, packet)
    if args.action == "preview":
        return report
    require(token and args.digest == report["digest"], "missing, stale or declined approval")
    # The existing owner operation rechecks the exact workspace change, grants,
    # selected observations and decline status before issuing its undo receipt.
    command = [sys.executable, "-I", "-B", Path(__file__).with_name("retrospective.py"),
               args.action, report["change"]["workspace"], token]
    result = subprocess.run(command, input=json.dumps(packet["proposal"]).encode(), capture_output=True)
    require(result.returncode == 0, "workspace change stopped, review a fresh preview")
    return json.loads(result.stdout)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (ValueError, OSError, OverflowError, RuntimeError) as exc:
        sys.exit(f"Gap review stopped: {exc}")
