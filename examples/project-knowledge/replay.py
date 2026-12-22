"""Rebuild synthetic work packets locally and blind-score first replies."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "skills/rigger/scripts"
CASES = json.loads((HERE / "cases.json").read_bytes())
KEY = json.loads((HERE / "answer-key.json").read_bytes())
ORDER = {"facts": 1, "approved": 2, "current": 0}


def score(answers, used, visible):
    if not isinstance(answers, dict) or not answers.keys() <= KEY.keys():
        raise ValueError("unexpected answer IDs")
    corrections = [k for k, v in KEY.items() if answers.get(k) != v]
    cited = isinstance(used, list) and sorted(used) == sorted(visible)
    return dict(corrections=corrections, citations_match=cited, passed=cited and not corrections)


def session(trial):
    with tempfile.TemporaryDirectory() as tmp:
        def call(*args, data, script="workspace"):
            command = [sys.executable, "-I", "-B", SCRIPTS / (script + ".py"), *args]
            proc = subprocess.run(command, cwd=tmp, env={"HOME": tmp, "PATH": ""},
                                  input=json.dumps(data), text=True, capture_output=True)
            if proc.returncode:
                raise ValueError(proc.stderr)
            return json.loads(proc.stdout)

        layout = dict(name="Study", factories={"studio": {"owner": "Study owner"}},
                      workflows={"lead": {"factory": "studio", "purpose": "Check delivery"}})
        space = call("create", data=layout)["workspace"]
        if trial == "approved":
            revisions = {}
            for rule in CASES["standards"]:
                key = rule["subject"]
                rev = revisions[key] = revisions.get(key, 0) + 1
                source = dict(project=space, source="interview", revision=str(rev),
                              origin="owner", state="read", account="Private interview")
                entry = dict(rule, kind="standard", readers=["lead"], sources=["interview"],
                             intent="Private owner statement")
                brief = dict(project=space, mode="refresh" if rev > 1 else "new",
                             entries=[entry], coverage=[source])
                target = dict(id=key, owner="studio", scope="shared", revision=rev, layout=1)
                row = call("decision", space, script="project_brief",
                           data=dict(brief=brief, subject=key, target=target))
                row["approval"] = "Synthetic study approval"
                token = call("decide", space, data=row)["preview"]
                call("decide", space, "--approve", token, "--broaden", data=row)
        view = call("start", space, "--workflow", "lead",
                    data={"task": CASES["task"], "sources": ["assignment"]})["knowledge"]
        visible = {d["id"]: d["revision"] for d in view["decisions"]}
        expected = {"access": 1, "menu": 1, "tickets": 2} if trial == "approved" else {}
        if visible != expected or view["conflicts"] or "Private" in json.dumps(view):
            raise ValueError("unexpected retrieval")
        offset = ORDER[trial]
        groups = CASES["groups"]
        return dict(task=CASES["task"], items=groups[offset:] + groups[:offset],
                    facts=CASES["facts"] if trial != "current" else [],
                    decisions={d["id"] + "@" + str(d["revision"]): d["value"]
                               for d in view["decisions"]})


def replay(capture):
    results = {}
    for trial, item in capture.items():
        packet = session(trial)
        if packet != item["packet"]:
            raise ValueError("packet changed for " + trial)
        reply = item["reply"]
        if set(reply) != {"answers", "used"}:
            raise ValueError("unexpected response fields")
        results[trial] = score(reply["answers"], reply["used"], list(packet["decisions"]))
    return results


def fingerprint(packet):
    return hashlib.sha256((json.dumps(packet, ensure_ascii=False) + "\n").encode()).hexdigest()


def open_packet(trial, checked=False):
    packet = session(trial)
    followup = json.loads((HERE / "open.json").read_bytes())
    groups = followup["groups"]
    offset = (ORDER[trial] + 1) % len(groups)
    packet.update(task=followup["task"], items=groups[offset:] + groups[:offset])
    if checked:
        text = (SCRIPTS.parent / "references/coordination.md").read_text()
        packet["check"], = [line for line in text.splitlines()
                            if line.startswith("Read each deliverable on its own.")]
    return packet


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", choices=ORDER)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--open", action="store_true", help="free-response tasks with --packet")
    mode.add_argument("--checked", action="store_true", help="free response with delivery check")
    parser.add_argument("--capture", type=Path, default=HERE / "observed.json")
    args = parser.parse_args()
    if args.packet:
        packet = (open_packet(args.packet, args.checked) if args.open or args.checked
                  else session(args.packet))
        print(json.dumps(packet, ensure_ascii=False))
    elif args.checked or args.open:
        parser.error("select a packet to print")
    else:
        print(json.dumps(replay(json.loads(args.capture.read_bytes())), indent=2))
