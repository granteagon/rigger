<h1><img src="assets/terminal-crane-34e49495.png" width="54" alt=""> Rigger</h1>

Give your coding agent a ticket. Rigger builds a workflow for your repo, works the ticket, and carries the lessons you approve into the next one.

| First ticket | Next ticket |
| --- | --- |
| Rigger reads your repo, sets up the skills and checks it needs, and starts work. | It reuses those skills and looks up relevant decisions, even in a fresh chat. |

## Getting started

**1. Install once.** Run this in a terminal with Node.js and `npx` available.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

**2. Give it work.** Open a fresh agent chat in your repo. If your tracker is connected, replace `${your_ticket}` with a ticket key or URL.

```text
$rigger ${your_ticket}
```

You can also describe the work in plain language, as in the example below. New workflows are private to your clone. [Installation options and troubleshooting](docs/install.md)

## Rigger in action

**You** “Rigger, fix the Retry button on failed imports. Give me a one-line update after each phase and stop when the local patch is ready for review.”

Here’s how that conversation could go on a repo’s first ticket.

- **Intake** · “I found the imports spec, the Retry handler, and the existing tests. I’ve set up a private workflow for this repo.”
- **Plan** · “I’ll reproduce the failure, patch the handler, and test a retry after a partial import.”
- **First patch** · “Retry works when zero rows were saved. I found a second case where some rows were already written.”

> [!IMPORTANT]
> **Rigger pauses.** “If 30 of 100 rows were saved, should Retry resume at row 31 or replay all 100? I checked the spec and earlier decisions. Both leave this open. I’ve saved the patch so we can pick up here.”

**You, after checking with the team** “Resume at row 31.”

- **Verify and review** · “The regression test retries a partial import. It passes and confirms the first 30 rows appear exactly once.”
- **Handoff** · “The local patch and test results are ready for review. I recorded the row-31 decision for this ticket.”

<details>
<summary><strong>See the evidence from a real run</strong></summary>

In our local replay of Click issue #2971, an error message pointed users to an environment variable named `None`. The first regression run had one failing case and one passing case. After the fix, both passed. You can follow the run from the [acceptance plan](examples/click/evidence/runs/2971/r1/plan.md) to the [test results](examples/click/evidence/runs/2971/r1/implementation.md) and [local handoff](examples/click/evidence/runs/2971/r1/delivery.md).

</details>

## What else can I hand it?

| Use case | Try saying |
| --- | --- |
| Build a UI from a design | “Rigger, add the empty state from the linked Figma frame. Show me the running component beside the design before handoff.” |
| Update a CLI tutorial | “Rigger, document the new option. Check our earlier tutorial decisions and run the example exactly as a reader would.” |
| Investigate a regression | “Rigger, reproduce this bug on the affected version. Show me a failing test before applying the fix.” |

## Make it yours

Tell Rigger how your team works. You can do this during setup or after a ticket shows you what to change.

| What you want | What to say in chat |
| --- | --- |
| Connect your references | “Setup only. Read specs from `docs/imports/`, use our Jira reader for tickets, and follow the Figma links for layout. Show me which sources you can open.” |
| Reuse or create a skill | “Use our accessibility skill for forms. If we have no import reviewer, create one. Show me where it keeps its review decisions.” |
| Teach it a lesson | “On future import changes, have the planner and reviewer check what happens if a retry processes the same row twice. Save that rule with a link to this finding.” |
| Move a review gate | “For UI tickets, pause after the first working patch. Show me the screenshot beside the Figma frame before you continue.” |

Specialist skills point to searchable Markdown files. A planner and a reviewer can consult the same approved rule when it applies. A ticket or PR comment can suggest a permanent rule or hook change. Each change needs separate approval from the authorized owner.

## See what carried over

We ran two practice tickets against **Click**, a Python library for building command-line tools. On the first ticket, we approved a rule for runnable tutorials: check the command name in the first line of `--help`.

Two fresh chats then got the same second ticket. Both produced a working tutorial. **Only the chat with the saved rule also tested the help line.** You can inspect the plans and assertions side by side. [See the two-ticket comparison](examples/click/recall.md)

## Common questions

<details>
<summary><strong>What if the ticket leaves a decision open?</strong></summary>

Bring the answer back with the ticket key or the run ID Rigger gave you. For example, enter `$rigger ${your_ticket} — resume at row 31` in chat. Rigger reopens the run and records the answer with the ticket.

```mermaid
flowchart LR
    work["Work the ticket"] --> check{"Need a decision?"}
    check -->|Yes| pause["Save and ask"]
    pause --> answer["Record your answer"]
    answer --> work
    check -->|No| next["Continue"]
```

[Follow a ticket through the gates](docs/workflow.md)

</details>

<details>
<summary><strong>Can I keep this private, share it, or use it in another repo?</strong></summary>

Install the builder once. Each clone gets its own private workflow under Git’s common directory, usually `.git/rigger/`. Linked worktrees share that state. To share with teammates, use `$rigger share`, review the proposed skills and decisions, and commit the ones you choose. Raw feedback and run logs stay local. [Private and team setup](docs/install.md#manage-factories)

</details>

<details>
<summary><strong>What actually enforces a gate?</strong></summary>

The agent follows the written steps. A required CI check, branch rule, or installed hook enforces a gate such as “tests must pass before merge.” You can ask for a local patch and test results as the handoff. [See the gates in Click’s generated skill](examples/click/click-cli-delivery/SKILL.md#gate-mechanisms-and-release-ownership)

</details>

<details>
<summary><strong>How do I upgrade an existing workflow?</strong></summary>

Update the installed builder, then run `$rigger upgrade` in the chat for each repo you want to update. Rigger reconciles the new instructions with your project’s skills, rules, and saved runs. [Upgrade instructions](docs/install.md#manage-factories)

</details>

[Replay a Click bug locally](examples/click/README.md) · [Read the builder skill](skills/rigger/SKILL.md) · [Compare related tools](docs/comparison.md)
