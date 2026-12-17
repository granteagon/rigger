# Rigger

**Rigger turns AI skills into workflows that learn.**

Connect the tools and references you already use. Rigger turns the corrections you approve into checks your whole team can use, so you spend less time fixing the same mistakes.

You shouldn’t have to write the perfect prompt every time you do the same job. Tell Rigger how you work, where to find the facts and what counts as done. Start with one task. Share the parts that work with other teams.

## Catch the mistake before it reaches a customer

You raise the price of a subscription. The website says $29.99. The signup button still opens a $19 checkout.

> $rigger We raised the monthly price for new subscribers to $29.99. Our pricing page shows $29.99. A test checkout through the signup button shows $19 a month in Stripe. The ad is missing. Tell me what matches, what needs fixing and what you can’t verify. Propose a check for next time. Change nothing.

| Source | What a reviewer should tell you |
| --- | --- |
| Pricing page | The monthly price matches the offer. |
| Stripe test checkout | Hold the launch. Check which price the signup button uses, then test the same path after the fix. |
| Ad | Still unverified. Ask for the draft and its destination link. |

**Keep the check even when the price changes.** Approve the new price for the teams that need it. Give them a reusable way to verify the plan, amount and billing period. Next time you change the price, you won’t have to remember to ask about checkout.

## Getting started

Choose a source your AI can check. A ticket and a Figma frame give a developer a target. A read-only database view can tell a shipping team whether it has enough boxes. Start with a pasted example or an export. Connect an API or service when the job needs fresh data.

[Choose a client and set up tools](docs/install.md) · [Connect a reference or service](skills/rigger/references/source-bindings.md)

The offline sample includes its own data. For local use you’ll need a skill-capable assistant, Node.js with npx and Python 3.9 or newer.

**1. Install Rigger** in your terminal. Choose your assistant if prompted.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

**2. Open a fresh chat** in Codex and paste this. In Claude Code, replace the first word with `/rigger`.

```text
$rigger Run the marketing example offline. Show both drafts and explain what changed. Save nothing.
```

Both drafts recommend the workshop invitation. **The difference is what you learn about the campaign that didn’t make the cut.** The first draft puts the product update on hold. After a request to explain each hold, the second tells you it got three qualified replies and needed five.

The example simulates that feedback. It saves no rule, contacts no one and spends nothing.

[Installation help](docs/install.md) · [Try the garden example](skills/rigger/references/starters.md) · [See the sample data](skills/rigger/fixtures/marketing.json)

## Why we built Rigger

In the design system that inspired Rigger, a change to one component could move a button somewhere else. The tests passed. A reviewer still had to ask whether anyone had looked at the other screens.

The first factory checked existing patterns before coding. After each pull request it waited for code review, checked the visual changes in Chromatic and repeated the review after fixes. Feedback from earlier reviews gave the planner and reviewer a head start on the next component.

The same idea works for a social video. The first time, you correct the framing. The next time, you add a check for approved music. Then you teach the workflow to embed the YouTube player on your website. Eventually, a few clips and a sentence about what happened are enough to start the job.

## What’s a factory?

A **factory** is the way you do a recurring job, written down so your AI can follow it. Your first one might check new offers against checkout. It can grow as the work does.

| When you need to… | Use |
| --- | --- |
| Review the next release | A new **run**, one attempt at the job |
| Answer a subscriber’s billing question | A separate **workflow**, the steps for one job |
| Keep ad spending under a different person’s control | A separate **factory** with its own owner and permissions |
| Group your ad and content factories under Marketing | A **discipline** |
| Pass reviewed work between Marketing and Sales | A **workspace** with an explicit handoff |
| Try someone else’s approach | A **Blueprint**, a template you can preview and adapt |

Ask `$rigger structure` to see how your current work fits together. [Explore a layered workspace](skills/rigger/references/workspaces.md) · [Share a decision](skills/rigger/references/shared-knowledge.md) · [Browse Blueprints](skills/rigger/references/blueprints.md)

### Share a lesson with your team

Ask `$rigger share` to prepare a local change. Approve the specific lesson for team use, review the files and commit them through your usual process. When teammates pull the change and use the team factory, their next review can use the same check. Private conversations and run histories stay local.

[Team setup and sharing](skills/rigger/references/factory-lifecycle.md#share-with-the-team) · [Choose who sees each decision](skills/rigger/references/shared-knowledge.md)

## Did the next run catch the mistake?

![A paid order for 12 custom shirts changed from Pack to Proof first after owner feedback.](assets/proof.svg)

In a synthetic print-shop study, an owner required a proof for paid custom orders of 12 or more shirts. Fresh sessions reviewing the same six orders went from **four correct labels to six** with that decision. All four unrelated errands stayed correct. Revoking the rule removed it from the next review.

[Replay the study](examples/learning-study/README.md) · [Inspect the saved answers](examples/learning-study/observed.json)

## You can also use Rigger for…

| Workflow | What you can improve |
| --- | --- |
| <img src="examples/workflows/shop.svg" width="116" alt="Shirt and proof sheet"> | [Print shop](examples/workflows/README.md#print-shop) · Fulfill orders more reliably with learning loops. **Replay** |
| <img src="examples/workflows/garden.svg" width="116" alt="Seedling and thermometer"> | [Garden care](examples/workflows/README.md#garden-care) · Protect seedlings with timely frost checks. **Replay** |
| <img src="examples/workflows/brand.svg" width="116" alt="Wordmark and swatches"> | [Brand launch](examples/workflows/README.md#brand-launch) · Keep your brand consistent across channels. **Concept** |
| <img src="examples/workflows/search.svg" width="116" alt="Magnifier over a source"> | [SEO and GEO](examples/workflows/README.md#search-visibility) · Give customers clear answers before they order. **Concept** |
| <img src="examples/workflows/social.svg" width="116" alt="Phone and envelope"> | [Social campaign](examples/workflows/README.md#social-campaign) · Keep every campaign in sync with bookings. **Concept** |
| <img src="examples/workflows/components.svg" width="116" alt="Button spacing measurement"> | [Design systems](examples/workflows/README.md#design-systems) · Catch visual regressions before you merge. **Replay** |
| <img src="examples/workflows/maintenance.svg" width="116" alt="Two independent checkouts"> | [Repository maintenance](examples/workflows/README.md#repository-maintenance) · Verify dependency updates across repositories. **Concept** |

## How we use Rigger to write about Rigger

We wrote a homepage about launching an app and left readers guessing what Rigger was. We went back to the founder’s experience, then used the same brief for the site and this README.

Our website, guides and README now share a [trial voice](site/voice.md). A separate reviewer checks what we can prove. [Explore the Content discipline](site/content.md) or [inspect the workspace definition](site/content.json).

## Take it further

- **Pick up where you left off.** Keep the run ID and ask Rigger to resume it in a fresh chat. [How private checkpoints work](skills/rigger/references/ordinary-tasks.md)
- **Verify a result.** Ask for the evidence behind each claim and what still needs checking. [Follow a real bug fix from failing test to handoff](examples/click/README.md)
- **Build a team around your work.** [Connect trusted sources](skills/rigger/references/source-bindings.md), [reuse a specialist](skills/rigger/references/specialist-memory.md) or [contribute a Blueprint](CONTRIBUTING.md).

[Detailed walkthrough](docs/walkthrough.md) · [Core 1.x compatibility](docs/compatibility.md) · [Updates and rollback](docs/updates.md) · [Releases](https://github.com/granteagon/rigger/releases)
