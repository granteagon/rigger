"""Exercise the launch example with Core in a disposable home. No model or network."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
HELPER = HERE.parent / "skills/rigger/scripts/workspace.py"
READERS = ["checkout", "page", "ad", "design", "reply"]


def replay():
    layout = json.loads((HERE / "launch.json").read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        def call(*args, data=None):
            result = subprocess.run(
                [sys.executable, "-I", "-B", HELPER, *args], cwd=tmp,
                env={"HOME": tmp, "PATH": ""}, input=json.dumps(data),
                text=True, check=True, capture_output=True)
            return json.loads(result.stdout)

        space = call("create", data=layout)["workspace"]

        def check(label, expected):
            visible = []
            for workflow in layout["workflows"]:
                knowledge = call("recall", space, workflow)
                if knowledge["conflicts"] or "private customer message" in json.dumps(knowledge):
                    raise RuntimeError("Unexpected disclosure or conflict")
                rows = knowledge["decisions"]
                if rows:
                    if len(rows) != 1 or rows[0]["revision"] != 1 or rows[0]["value"] != rule["value"]:
                        raise RuntimeError("Wrong decision")
                    visible.append(workflow)
            if sorted(visible) != sorted(expected):
                raise RuntimeError(f"{label} returned unexpected readers {visible}")
            print(label, ", ".join(visible) or "none")

        rule = dict(id="monthly", owner="planning", subject="subscription-price",
                    value="New subscribers pay $29.99 a month. Existing subscriptions stay at their current price.",
                    rationale="private customer message", evidence="synthetic price list",
                    approval="simulated founder", audience=READERS, scope="shared")
        check("Before approval:", [])
        runs = {}
        for revision, status in enumerate(("approved", "revoked"), 1):
            row = dict(rule, revision=revision, status=status)
            preview = call("decide", space, data=row)
            extra = ["--broaden"] if preview["broader_sharing"] else []
            call("decide", space, "--approve", preview["preview"], *extra, data=row)
            check(f"Revision {revision} ({status}):", READERS if revision == 1 else [])
            if status == "approved":
                for workflow in ("reply", "budget"):
                    brief = {"task": layout["workflows"][workflow]["purpose"], "sources": ["pricing brief"]}
                    runs[workflow] = call("start", space, "--workflow", workflow, data=brief)["run"]

        affected = call("impact", space, rule["id"])["recheck"]
        if [(row["run"], row["used_revision"]) for row in affected] != [(runs["reply"], 1)]:
            raise RuntimeError("Expected only the support reply to depend on revision 1")
        for workflow, run in runs.items():
            expected = [rule["id"]] if workflow == "reply" else []
            if call("resume", run)["recheck"] != expected:
                raise RuntimeError(f"Unexpected review on resume for {workflow}")
        print("Recheck after revocation: reply only")


if __name__ == "__main__":
    replay()
