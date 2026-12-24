# Working with Rigger

Rigger helps your AI assistant use several skills on one job. It remembers the checks you approve so you don’t have to explain them again.

## Find a Blueprint

[Browse the starter catalog](../skills/rigger/references/starters.md) for individual workflows and bundles. Ask `$rigger setup` what your installed version includes. Use **Social Media Team** for launch posts and **Content Team** to check whether readers understand a page and its next step.

[Try Content Team](../skills/rigger/references/starters.md#content-team) in Core 1.4. The sample shows why a reviewer held a promise of instant booking on a page that only takes requests. Try the example first, then preview the skills and sources your workspace would need.

## Your first social posts

**Without Rigger**, you find the skills, connect your tools and brief each specialist. A new opening means another round of instructions to every writer and designer.

**With Rigger**, you brief the team once. Strategy picks the audience and Brand supplies the voice guide. Marketing finds a story in the evidence, Ad Production illustrates it and Social Media writes for each channel.

For *Teach It Once*, we built Rigger’s team in stages. The first batch included three X posts, a LinkedIn post, a Reddit discussion and three YouTube pieces. The team sent all eight drafts for review. You decide which accounts to connect and what to publish.

### What does one edit change?

Here are two adapted drafts based on the [six-order print shop test](../examples/learning-study/README.md).

**X**

> 11 custom shirts? Pack them. 12? Send a proof first.
>
> We taught our AI that rule, then opened a fresh chat. It got all six simulated orders right.

**LinkedIn**

> Would your AI remember a correction tomorrow?
>
> Our simulated print shop needed proofs for large custom orders. In a fresh chat, the assistant missed two. With the rule we’d approved, it caught both.

Tell the team **“Lead with the results.”** The X post now opens with “4 out of 6 orders right. Then 6 out of 6.” LinkedIn opens with “Two missed proofs dropped to zero.” [Try the edit on both posts](https://granteagon.github.io/rigger/guide/#results).

**Rigger is not a black box.** Ask which source backs a number or which brand rule shaped a draft. Approve a rule for future posts if you want the team to use it again.

## Getting started

**1. Install once.** Run this in a terminal with Node.js, `npx` and Python 3.9 or later.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

**2. Give Rigger your brief.** Attach a brand guide or a post you like and include a link or notes about what you’re promoting. Copy the request for your assistant into a new chat.

**Codex**

```text
$rigger Build me a social media team that sounds like my brand. Keep going until my first posts are ready to review.
```

**Claude Code**

```text
/rigger Build me a social media team that sounds like my brand. Keep going until my first posts are ready to review.
```

Rigger may ask which audience to reach or which tools it can use. You can draft posts before connecting a social account. Review the copy and choose what to publish.

## What needs my attention?

Try the offline Solo Founder example with simulated reports. It saves nothing.

> $rigger Show me the Solo Founder example. What needs my attention?

- **Strategy.** Local pickup meets the 30% margin target. Rush delivery falls short at 19%.
- **Product.** Unclear pickup times came up in four interviews. Three are enough to act. Color choices came up only twice.
- **Engineering.** Navigation fix passed every test. Search update failed two.
- **Marketing.** Workshop invitation got seven qualified replies. Product update got three. Each campaign needs five.

### Why was the search update on hold?

Two tests failed on the search update. Every test has to pass. The [sample data](../skills/rigger/fixtures/engineering.json) gives the count, but it doesn’t name the tests. Rigger didn’t run them.

After trying the sample, ask in the same chat.

> Why did you put the search update on hold? Show me what you checked.

For your own work, ask “Which skill reviewed this? Which saved rule applied? Can I see the result?” Ask for the file, test report or record you can check. If a source was missing, the answer should say what’s still unknown.

To see the difference between work and approval, [inspect a recorded bug fix](../examples/click/README.md#inspect-the-work). One test failed before the fix. Both passed afterward. The [reviewer accepted the local fix](../examples/click/evidence/runs/2971/r1/review/round-1/decisions.md). That decision didn’t publish a release.

## Run a job and review the evidence

Attach an order export. If your shop already has packing rules, Rigger can use them when it prepares the list.

> Rigger, what can we pack tomorrow? Group the list by size and color.

You get a draft, a reason for each hold and a private run ID. [Try a garden task or resume a run](../skills/rigger/references/ordinary-tasks.md). Use the run ID to resume this list. To change future lists, approve a reusable check separately.

## When sources disagree

> Rigger, the order export says paid and the payment report says pending. Which orders can we pack?

Rigger should flag the conflict and ask which source is current before clearing the order. If the assistant can’t read the service, supply a dated export. [Check sources and keep actions separate](../skills/rigger/references/source-bindings.md).

## Try an optional starter

Ask for `$rigger setup` to describe a repeatable outcome, browse starters or skip setup. [Save a private draft and resume later](../skills/rigger/references/setup.md). You can always start with one task.

[Run the offline examples](../skills/rigger/references/starters.md) to see a first draft, one simulated approval and a second draft that explains each hold. Try Essentials, Solo Founder, a print shop or an individual workflow for engineering, marketing, strategy or product management. No live accounts are needed.

> Rigger, preview packing and customer care together. I have an order export and a table reader. What else do I need?

The two [Blueprints](../skills/rigger/references/blueprints.md) can reuse the same reader. Customer care also needs a returns policy. The preview shows what's missing before you choose a setup. Have a different use in mind? [Contribute a Blueprint](../CONTRIBUTING.md) using a working library example.

Already have a useful workflow? [Preview a portable Blueprint](../skills/rigger/references/exchange.md) and replace private details with source questions. A recipient can try the example offline before connecting anything.

## When one workflow becomes several

You can start with a single packing list. If customer support needs different checks, give it a separate workflow. If another person owns those decisions, give that work its own factory. Group related factories into disciplines only when the labels help.

Ask `$rigger structure` to see who owns the work. A [workspace](../skills/rigger/references/workspaces.md) connects those workflows. Sharing a [decision](../skills/rigger/references/shared-knowledge.md) with packing and support leaves the customer conversation private.

## Start a repository task

Open your project and replace `${your_ticket}` with a ticket key or URL.

```text
$rigger ${your_ticket}
```

You can also describe the work in plain language, as in the example below. New repository workflows are private to your clone. [Installation options and troubleshooting](install.md)

## Rigger in action

**You** “Rigger, fix the Retry button on failed imports. Let me know when the patch is ready to review.”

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

In our local replay of Click issue #2971, an error message pointed users to an environment variable named `None`. The first regression run had one failing case and one passing case. After the fix, both passed. You can follow the run from the [acceptance plan](../examples/click/evidence/runs/2971/r1/plan.md) to the [test results](../examples/click/evidence/runs/2971/r1/implementation.md) and [local handoff](../examples/click/evidence/runs/2971/r1/delivery.md).

</details>

## Add your services through skills

Match each question to a source. Jira, Linear or monday.com can supply the ticket. Figma can settle a layout question. Confluence or a Markdown file can define behavior.

> Rigger, can you set up our Imports project? We track tickets in Linear, keep designs in Figma and write specs in Confluence.

A **reader skill** tells the assistant when and how to fetch a reference. Reuse one you trust or ask Rigger to create one with an existing connection.

> Rigger, keep using Linear for tickets. Our rollout dates are on this monday.com board. Can you use that for dates?

The project catalog records where and when to look. If access fails, you can supply an export. The original stays in its service.

## Where does a skill’s memory live?

Rigger keeps approved decisions separate from your installed skill. Our editor uses Humanizer to [review the wording in this guide](https://granteagon.github.io/rigger/guide/learning/#editorial). Rigger supplies our voice guide for that job. You can use the same skill with a different client’s rules without editing the skill.

| What the assistant needs | Where it looks |
| --- | --- |
| How to do the work | The installed skill |
| Which project rules apply | Markdown files listed in the [specialist catalog](../skills/rigger/references/specialist-memory.md) |
| Which decisions a workflow can use | The [workspace record](../skills/rigger/references/shared-knowledge.md) when the job starts or resumes |

Try this in a project you’ve already set up.

> Rigger, which skill did you use here? What did it remember from last time?

Expect a skill reference and a list of decisions. An empty list is valid. If a file is missing or rules conflict, resolve that first. The skill alone won’t automatically load project decisions.

![Example with Jira, Figma and Confluence selected and Linear and monday.com left optional. Reader skills bring relevant references into a ticket. After review, the owner approves lessons for the project library. Across three tickets, the same skills and source links gain an empty-state check and a retry check. The next ticket searches that growing collection.](../assets/project-library-loop.png)

**What carries over?** A reviewer catches a missing empty state on one import screen and a retry bug on the next. Approve both checks. A fresh chat can now plan for both. The project’s Markdown files record where each decision came from and when it applies.

### Try it on the next job

Fixing one import tutorial doesn’t change the next one. To keep the check, the project owner can approve it separately.

> Yes, save that for import tutorials in this clone. Always show how to resume a failed import.

In a fresh chat in the same checkout, ask Rigger to plan an import tutorial. Look for the saved decision and a partial failure example. Try a billing tutorial next. That plan should omit the import check. [Compare two practice tickets](../examples/click/recall.md).

## Make it yours

Tell Rigger how your team works. You can do this during setup or after a ticket shows you what to change.

| What you want | What to say in chat |
| --- | --- |
| Reuse or create a skill | “Use our accessibility skill for forms. Can you also set up a reviewer for imports?” |
| Teach it a lesson | “Save this check for future import changes. Retrying a row twice should never create a duplicate.” |
| Move a review gate | “For UI tickets, pause after the first working patch. Show me the screenshot beside the Figma frame before you continue.” |

A planner and a reviewer can consult the same approved rule when it applies. A ticket or PR comment can suggest a permanent rule or hook change. Each change needs separate approval from the authorized owner.

## See what carried over

In a Click exercise, the simulated owner approved one check for runnable tutorials. Verify the command name on the first line of `--help`.

Two fresh chats got the same follow-up ticket. Both produced a working tutorial. **Only the chat with the saved rule tested the help line.** [Compare the plans and assertions](../examples/click/recall.md).

In a [seven-session study](../examples/learning-study/README.md), approved decisions cut corrections from four to zero across 12 sample items. Unrelated errands stayed unchanged. Replay the checks to see what happened after revocation.

## What else can I hand it?

| Use case | Try saying |
| --- | --- |
| Build a UI from a design | “Rigger, add the empty state from the linked Figma frame. Show me the running component beside the design before handoff.” |
| Update a CLI tutorial | “Rigger, document the new option. Check our earlier tutorial decisions and run the example exactly as a reader would.” |
| Investigate a regression | “Rigger, reproduce this bug on the affected version. Show me a failing test before applying the fix.” |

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

[Follow a ticket through the gates](workflow.md)

</details>

<details>
<summary><strong>Can I keep this private, share it, or use it in another repo?</strong></summary>

Each clone keeps private workflows in Git’s common directory, usually `.git/rigger/`. Linked worktrees share that state. Use `$rigger share` to prepare team files. Review and commit only what you intend to share. Raw feedback and run logs stay local. [Private and team setup](install.md#manage-factories)

</details>

<details>
<summary><strong>What actually enforces a gate?</strong></summary>

The agent follows the written steps. A required CI check, branch rule, or installed hook enforces a gate such as “tests must pass before merge.” You can ask for a local patch and test results as the handoff. [See the gates in Click’s generated skill](../examples/click/click-cli-delivery/SKILL.md#gate-mechanisms-and-release-ownership)

</details>

<details>
<summary><strong>How do I upgrade an existing workflow?</strong></summary>

Update the installed builder, then run `$rigger upgrade` in the chat for each repo you want to update. Rigger reconciles the new instructions with your project’s skills, rules, and saved runs. [Upgrade instructions](install.md#manage-factories)

</details>

[Replay a Click bug locally](../examples/click/README.md) · [Read the builder skill](../skills/rigger/SKILL.md) · [Compare related tools](comparison.md)
