<p align="center">
  <img src="assets/terminal-crane-34e49495.png" width="140" alt="Rigger’s orange terminal-style crane lifting a folder">
</p>

<h1 align="center">Rigger</h1>

## A workflow scaffold that grows with your team

![First ticket — Build the scaffold. Run the ticket. Next ticket — Reuse the skills and saved decisions. Invoke Rigger in chat with $rigger ${your_ticket}.](assets/ticket-scaffold-3c8a7ba5.png)

Rigger is an agent skill. Give it a ticket and it reads your repo’s contributor guide, tests, and release instructions to build a starting set of skills and review gates. Then it works the ticket.

You shape the scaffold as you use it. If a reviewer catches a retry bug, you can teach the review skill to check that case on future tickets. If catching it earlier would help, you can move the check into planning. The skills and decisions live in searchable Markdown, so the next agent can use what your team learned.

## Getting started

### Install Rigger and open your repo

Run this once in your terminal with Node.js and `npx` available. Then open a new agent session in the repository where you work. [Manual install and troubleshooting](docs/install.md)

```sh
npx skills add granteagon/rigger --skill rigger -g
```

### Tell Rigger where your team keeps things

You can start with a ticket right away. To inspect the factory first, ask for **setup only**. Give it the paths, links, and skill names you use today. For example, a developer on an imports team might say:

> Rigger, set up a private factory for this repo. Setup only. Our tickets are in Jira. Use our existing Jira reader. Product specs live in the Imports space in Confluence, API contracts in `docs/api/`, and design frames are linked from each ticket. Use the spec for behavior and Figma for layout. If they disagree about behavior, ask me. Show me which sources you can read and which need a connection.

During setup, Rigger inspects the repo and available skills. It records where to look when a ticket needs a particular reference. Give it your actual space URL, folder path, or design link. For a source your agent can’t access, you can supply an export or paste the relevant section.

### Reuse the skills you have and create the ones you need

> Use our existing accessibility review skill for changes to forms. If we don’t have an import-review skill, create one for changes to retry behavior. Have it check our API contract and earlier approved retry decisions. Show me its instructions and where it stores those decisions.

You should be able to open the delivery skill, see when it calls each specialist, and follow a link to the specialist’s searchable Markdown memory. A planner and a reviewer can consult the same decision on later tickets.

### Give it work in your own words

> Rigger, fix the Retry button on failed imports. An import that saved the first 30 rows should resume at row 31. Use the imports spec, add a regression test, and stop when the local patch is ready for review.

If you have a tracker ticket, the short form works too. In **agent chat**, replace the entire `${your_ticket}` placeholder with your ticket key or URL. If your client uses a skill picker, select `rigger` and give it the same request.

```text
$rigger ${your_ticket}
```

On first use, Rigger builds the factory and continues with the request. Later tickets reuse it.

### Refine the workflow after a run

Tell Rigger what happened, what you want to change, and whether it should apply to future tickets. Two examples:

- **Refine a skill.** “The import reviewer caught a duplicate row on retry. Add this rule to our private import-review skill for future retry changes: test what happens when the same row is processed twice. Link the rule to this finding.”
- **Change a gate.** “For UI tickets in this repo, move screenshot review to immediately after the first working patch. Save the screenshot beside its Figma frame and pause for my approval. Keep backend-only tickets on the existing path.”

Ask to see the edited instructions and try them on the next matching ticket. These examples change the written workflow. Installing a hook or changing a CI check requires separate, explicit owner approval for that change. A suggestion in a ticket or PR comment stays a proposal. [How Rigger records decisions](docs/workflow.md#what-becomes-a-rule)

## What happens when the ticket is unclear?

```mermaid
flowchart LR
    work["Work the ticket"] --> check{"Decision needed?"}
    check -->|Yes| pause["Save the run and ask"]
    pause --> answer["Record your answer"]
    answer --> work
    check -->|No| next["Continue to the next phase"]
```

Say a ticket asks for a **Retry** button. During implementation, the agent discovers that an import can fail after saving some rows. It checks the ticket, linked specs, and relevant decisions from earlier work. If they leave the behavior open, it saves the run and gives you a question you can take to the team.

> If an import fails after saving 30 of 100 rows, should Retry resume at row 31 or replay all 100 with duplicate protection?

Bring the answer back with the same ticket, for example `$rigger ${your_ticket} — resume at row 31`. The agent reopens the saved work, updates the plan, and tests the agreed behavior. The answer stays with that ticket unless you approve a rule with wider scope. [Walk through the handoff](docs/workflow.md#hand-a-jira-ticket-to-the-factory)

## What does the next ticket remember?

Rigger builds or reuses specialist skills for work your repo actually does. Each specialist points to searchable text files. A planner and a reviewer can look up the same decision, including where it came from and when it applies. Ordinary text search is enough.

We tried this on **Click**, a Python library for building command-line tools. In the first of two practice tickets, a reviewer asked for every runnable tutorial to check the command name printed by `--help`. We approved that convention for the exercise. Then we gave two fresh sessions the same second ticket asking for a walkthrough that echoes a destination.

Neither session saw the first ticket's conversation or code. Both tests passed. Only the session that found the specialist’s rule checked the first help line. Its plan cited the decision, and an independent reviewer traced the assertion back to that same file. [Two-ticket Click test](examples/click/recall.md)

## Common questions

**Do I need Jira, Figma, or a particular model?**

You can start with pasted ticket text. If your project has a Jira reader or another ticket connector, Rigger can bind it during setup so a ticket key is enough. Planning connects requirements to the docs, design frames, and tests available to the agent. The factory can use one agent or split work among specialists.

**Can I use this at work without adding factory files to a PR?**

Yes. New factories are private by default. In an ordinary clone, their skills, decisions, and run logs live under `.git/rigger/`. The patch for the ticket appears in your working tree as usual. One builder installation serves multiple repositories. Each clone has its own private state, and linked worktrees share their clone's state.

**What if my team wants the factory too?**

Type `$rigger share` to prepare a local diff with portable skill definitions. You choose which approved decisions to include. Raw feedback and run logs stay local. Review and commit the files through your usual process, then use `$rigger use team mode` to select them. [Private and team setup](docs/install.md#manage-factories)

**What changes when I upgrade Rigger?**

Update the installed builder, then type `$rigger upgrade` in each repo you want to upgrade. It reconciles the new instructions with your project rules, specialist skills, and saved runs. [Upgrade instructions](docs/install.md#manage-factories)

**Who enforces the gates? Can it ship code?**

The agent follows the written steps and records which checks ran. A gate such as “tests must pass before merge” gets its enforcement from a configured hook, CI job, or branch rule. The factory identifies those mechanisms and who can authorize release. A ticket or review comment can propose a hook change or lasting rule. Applying it requires separate approval from the authorized owner in the agent session. You can ask for a local patch and test results as the handoff. [Inspect the gates in the generated Click skill](examples/click/click-cli-delivery/SKILL.md#gate-mechanisms-and-release-ownership)

## Replay a real bug locally

Click 8.2.1 could tell users to check an environment variable named `None`. With Git, uv, and Python 3.13, you can reproduce that bug and verify the recorded fix without an agent account.

```sh
git clone https://github.com/granteagon/rigger.git
cd rigger
sh examples/click/replay.sh
```

The script prints the location of a temporary checkout and its logs. Expect one failing case before the fix and two passing cases afterward. Add `--full` for the full local test suite and type check. [Replay guide](examples/click/README.md) · [Test plan](examples/click/evidence/runs/2971/r1/plan.md) · [Review decision](examples/click/evidence/runs/2971/r1/review/round-1/decisions.md)

[Read the builder skill](skills/rigger/SKILL.md) · [Compare related tools](docs/comparison.md)
