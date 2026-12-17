<h1><img src="assets/terminal-crane-34e49495.png" width="54" alt=""> Rigger</h1>

Give Rigger a task and a source you trust. It builds a workflow, checks the result against that source and suggests what to improve next time. You decide which lessons to keep.

![Example with Jira, Figma and Confluence selected and Linear and monday.com left optional. Reader skills bring relevant references into a ticket. After review, the owner approves lessons for the project library. Across three tickets, the same skills and source links gain an empty-state check and a retry check. The next ticket searches that growing collection.](assets/project-library-loop.png)

**What gets smarter?** The first time you build an imports screen, a reviewer might spot a missing empty state. Approve that check for future import screens and the planner can pick it up on ticket two. If that review uncovers a retry issue, you can add a second check. By ticket three, a fresh agent can plan for both using the same specialist skill. The library holds searchable Markdown, including where each decision came from and when it applies.

## Getting started

**1. Install once.** Run this in a terminal with Node.js and `npx` available.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

**2. Give it work.** Open a fresh chat. Attach an order export and try this without a repository.

> Rigger, draft tomorrow’s packing list. Group items by size and color, hold unpaid orders and flag anything you can’t reconcile.

You get the draft, the evidence behind any holds and an ID to resume privately. [Try a garden workflow or see how checkpoints work](skills/rigger/references/ordinary-tasks.md). Local checkpoints require Python 3.9 or newer.

**Working in a repository?** Open your project and replace `${your_ticket}` with a ticket key or URL.

```text
$rigger ${your_ticket}
```

You can also describe the work in plain language, as in the example below. New repository workflows are private to your clone. [Installation options and troubleshooting](docs/install.md)

## Try an optional starter

Ask for `$rigger setup` to describe a repeatable outcome, browse starters or skip setup. [Save a private draft and resume later](skills/rigger/references/setup.md). You can always start with one task.

> Rigger, show me how the garden example handles a frost forecast and an old sensor reading.

[Run the offline examples](skills/rigger/references/starters.md) to see a first draft, one simulated approval and a second draft that explains each hold. Try Essentials, Solo Founder, a print shop or an individual workflow for engineering, marketing, strategy or product management. No live accounts are needed.

> Rigger, preview packing and customer care together. I have an order export and a table reader. What else do I need?

The two [Blueprints](skills/rigger/references/blueprints.md) can reuse the same reader. Customer care also needs a returns policy. The preview shows what's missing before you choose a setup. Have a different use in mind? [Contribute a Blueprint](CONTRIBUTING.md) using a working library example.

Already have a useful workflow? [Preview a portable Blueprint](skills/rigger/references/exchange.md) and replace private details with source questions. A recipient can try the example offline before connecting anything.

## When one workflow becomes several

You can start with a single packing list. If customer support needs different checks, give it a separate workflow. If another person owns those decisions, give that work its own factory. Group related factories into disciplines only when the labels help.

> Rigger, show me the structure of our brand launch. Who needs to review their work if we change the name?

In the [brand launch example](skills/rigger/references/workspaces.md#show-the-structure), strategy hands a brief to naming. Design sends artwork to web and social. Both teams reuse the same voice reviewer. A change to an [approved brand name](skills/rigger/references/shared-knowledge.md#brand-change-example) flags the earlier drafts that used it. The original naming discussion stays private.

A checkout can also serve multiple practices. A component workflow might require a visual comparison, while a remediation workflow needs an inventory and tests across two repositories. Use `$rigger structure` to see who owns each workflow and which resources it uses. [Explore the workspace guide](skills/rigger/references/workspaces.md).

## When sources disagree

> Rigger, use this morning’s forecast, the sensor export and the basil guide. Should I water now? Recommend only.

A stale sensor reading leaves a gap. Rigger can still cite the rain forecast and show when the guide calls for another measurement. If a design service is unavailable, it can review a supplied frame against the selected version of a component guide. [See how Rigger checks sources and keeps actions separate](skills/rigger/references/source-bindings.md).

## Add your services through skills

Choose the sources that answer questions for *your* repo. Tickets might live in Jira, Linear, or monday.com. A Figma frame can settle layout questions, a Confluence page can define behavior, and a Markdown file in the repo can do either. You can start with a single file and add a service later.

> Rigger, setup only. Use our Linear skill for tickets in the Imports project. For UI changes, read the Figma frame linked on the issue. Use the Imports spec in Confluence for behavior. Try each reader on the link I provide and show me what you could read.

A **reader skill** teaches the agent when and how to fetch a reference. Rigger reuses the reader you already have. If one is missing, ask it to create a skill around a connector or CLI your agent can already use. Try this in chat.

> Rigger, add our monday.com board as a source for rollout dates. If we need a reader skill, create one using our existing connection. Keep Linear as the ticket tracker.

Rigger records the reader, source location, and when to use them in the project’s skill catalog. On a later ticket the agent can follow that entry and fetch the relevant item itself. If the agent lacks access, Rigger identifies the missing connection and can work from a supplied export. The source stays in its service. The library keeps the reference and any reusable decisions you approve.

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
| Reuse or create a skill | “Use our accessibility skill for forms. If we have no import reviewer, create one. Show me where it keeps its review decisions.” |
| Teach it a lesson | “On future import changes, have the planner and reviewer check what happens if a retry processes the same row twice. Save that rule with a link to this finding.” |
| Move a review gate | “For UI tickets, pause after the first working patch. Show me the screenshot beside the Figma frame before you continue.” |

Specialist skills point to searchable Markdown files. A planner and a reviewer can consult the same approved rule when it applies. A ticket or PR comment can suggest a permanent rule or hook change. Each change needs separate approval from the authorized owner.

## See what carried over

We ran two practice tickets against **Click**, a Python library for building command-line tools. On the first ticket, we approved a rule for runnable tutorials: check the command name in the first line of `--help`.

Two fresh chats then got the same second ticket. Both produced a working tutorial. **Only the chat with the saved rule also tested the help line.** You can inspect the plans and assertions side by side. [See the two-ticket comparison](examples/click/recall.md)

In a separate [seven-session study](examples/learning-study/README.md), a print shop and a component team each taught Rigger one local exception. Without the approved decisions, the two drafts needed four label corrections across 12 items. With the decisions, they needed none. The unrelated task stayed unchanged. You can replay the checks, inspect every response and see what happened after revocation.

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
