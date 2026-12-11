<p align="center">
  <img src="assets/rigger.png" width="200" alt="Rigger. An orange crane in the shape of the letter R.">
</p>

# Rigger

**Build a code factory for your repo. Give it a ticket.**

Rigger reads your contributor guide, tests, and release workflow, then writes a delivery skill for your project. Give that skill a ticket and it works through the gates. When a decision needs the team, it saves the run, gives you the question, and picks up where it left off when you bring back the answer.

Here’s what one run produced for a real Click bug.

```text
Job       Pallets Click #2971 · an error named an environment variable “None”
Plan      Omit the nonexistent name. Keep the explicitly configured name.
Before    1 failing case · 1 passing case
After     2 passing cases · 740 passed in the full local suite
Review    Automatic prefixes raised a separate question. Recorded and deferred.
Delivery  Locally reviewed patch
```

[Read the two-case plan](examples/click/evidence/runs/2971/r1/plan.md) · [See the review decision](examples/click/evidence/runs/2971/r1/review/round-1/decisions.md) · [Reproduce the result](examples/click/README.md)

## Install and build your first factory

From the repository you want to equip, install the skill for Codex:

```sh
npx skills add granteagon/rigger -a codex
```

Open a new Codex session in that repository and give it a ticket:

```text
$rigger APP-42
```

Substitute your ticket key or URL. On first use, Rigger builds the repository’s delivery skill and immediately uses it to work the ticket. Later tickets use the same factory. To inspect the factory before running a ticket, ask Rigger for setup only. [Manual installation and troubleshooting](docs/install.md)

If the first development pass reveals a decision for the team, the skill saves the current run and gives you questions to forward. Bring the answers back with the same ticket to resume. [Ticket handoff and resume example](docs/workflow.md#hand-a-jira-ticket-to-the-factory)

## Try the Click example

With Git, uv, and Python 3.13 available:

```sh
git clone https://github.com/granteagon/rigger.git
cd rigger
sh examples/click/replay.sh
```

The replay checks out Click 8.2.1 in a fresh temporary directory and runs the same test twice. The first run exposes the defect. The second verifies the repair. Add `--full` to run the full local tox suite and mypy. [See the generated Click skill and step-by-step replay](examples/click/README.md)

## When to use it

Use Rigger when asking “did tests pass?” still leaves someone to reconstruct **which revision was reviewed, which behavior was protected, or why a finding was deferred**. The orchestrator keeps those answers in one run folder. A worker can read the project’s shared facts and return evidence without rewriting another worker’s account of the run.

The output is a Markdown workflow. A phase instruction depends on the agent following it. Tests produce executable evidence when invoked. A required CI check or a hook needs configuration in its host. The generated skill identifies which of those mechanisms your repository actually has.

[How a run works](docs/workflow.md) · [Read the builder itself](skills/rigger/SKILL.md) · [Compare Forge, Codex Harness, and Compound Engineering](docs/comparison.md)
