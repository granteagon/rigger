<p align="center">
  <img src="assets/rigger.png" width="108" alt="Rigger crane mark">
</p>

<h1 align="center">Rigger</h1>

**Rigger builds a reusable ticket workflow for your coding agent.** Give it a ticket in your repository. On the first run, it reads your contributor guide, tests, and release instructions, then writes the skills your agent needs to plan, implement, and review the change. It starts the ticket in that same session.

![An orange crane lifting a file folder. On the first ticket, Rigger builds the repository’s workflow and runs it. On later tickets, it reuses the skills and saved decisions.](assets/first-ticket.png)

The workflow lives in Markdown files you can read and edit. When a ticket leaves a decision open, your agent checks earlier answers before asking you. When you approve a lesson for future work, another agent can find it on the next ticket.

## Try it on your repo

In your terminal, install Rigger once for your user account. This command uses Node.js and `npx`.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

Open a **new agent session in your repository**. Invoke the skill with your ticket key or URL. The examples use the `$rigger` shorthand. If your client uses a skill picker or a different prefix, select `rigger` and give it the same text.

```text
$rigger APP-42
```

On the first ticket, Rigger builds the factory and starts the work in the same chat. If you'd like to see what it builds before giving it a ticket, type `$rigger setup only`. It will show you where it put the files. [Manual install and troubleshooting](docs/install.md)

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

Bring the answer back with the same ticket, for example `$rigger APP-42 — resume at row 31`. The agent reopens the saved work, updates the plan, and tests the agreed behavior. The answer stays with that ticket unless you approve a rule with wider scope. [Walk through the handoff](docs/workflow.md#hand-a-jira-ticket-to-the-factory)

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
