# Rigger

**Rigger is a skill that helps your AI work like a team.** A writer drafts your pitch. A reviewer catches a promise you can’t keep. Approve the correction and sales can use it in the next customer reply.

## Getting started

Try a marketing review with sample data. You’ll need an AI assistant that supports skills, Node.js with `npx`, and Python 3.9 or newer.

**1. Install Rigger** in your terminal. Choose your assistant if prompted.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

**2. Open a fresh chat** and paste this.

```text
$rigger Run the marketing example offline. Show both drafts and explain what changed. Save nothing.
```

**The first draft** recommends a workshop invitation and puts a product update on hold. The second tells you why it missed the cutoff. It got three qualified replies and needed five. The example simulates feedback without saving a rule, contacting customers or spending money.

[Installation help](docs/install.md) · [Try the garden example](skills/rigger/references/starters.md) · [See the sample data](skills/rigger/fixtures/marketing.json)

## “My AI keeps missing important details.”

Imagine you sell pet portraits. Buyers approve a preview called a proof before you print. Your AI writes **“Delivered in two days.”** Your shop policy says **“Ships within two business days after you approve the proof.”** A customer buying a birthday gift cares about the difference.

Try this in your assistant.

> $rigger Check this ad against our policy. The ad says “Delivered in two days.” We ship within two business days after proof approval. Rewrite the ad, show what you corrected and propose a check for future drafts. Don’t publish or save a rule.

Here’s how the work fits together.

1. **Write** an ad using the shop policy.
2. **Review** each promise against the policy. Flag anything the writer can’t support.
3. **Learn** from the correction. You decide whether the ad writer and sales assistant should use the same rule.

Now the ad can say “See your portrait before we print it.” When a buyer asks about Friday, sales can explain the shipping window and ask for the destination before promising a date.

That’s a **learning loop**. A **skill** gives your AI repeatable instructions, like how to check a promise. **Shared memory** is the specific decision you want other jobs to use. You can share either one without sharing the original customer conversation.

## Can I use my existing skills?

Yes. Tell Rigger what you need and name the skills you trust. One assistant can use your writing skill to draft an ad, then use your price checker to compare it with the catalog.

> $rigger Plan a marketing team for my shop. Reuse my writing and review skills where they fit. Show what each one reads, what it produces, what’s missing and where I sign off. Plan only.

Look for a clear handoff. If the catalog is missing, the reviewer should flag the price as unverified. Ask to see the instructions and evidence behind any step. [See how Rigger connects skills](skills/rigger/references/specialist-memory.md).

## What’s a factory?

A **factory** is a set of instructions, tools and checks for work you do again and again. Think of your shop’s way of taking an order from a customer’s photo to an approved print. You can start with one job and run it yourself.

| When you need to… | Use |
| --- | --- |
| Handle another order the same way | A new **run**, one attempt at the job |
| Give customer replies a different checklist | A separate **workflow**, the steps for one job |
| Keep ad spending under a different person’s control | A separate **factory** with its own owner and permissions |
| Group your ad and content factories under Marketing | A **discipline** |
| Pass reviewed work between Marketing and Sales | A **workspace** with an explicit handoff |
| Start with a pattern someone else has tested | A **Blueprint**, a template you can preview and adapt |

Ask `$rigger structure` to see how your current work fits together. [Explore a layered workspace](skills/rigger/references/workspaces.md) · [Share a decision](skills/rigger/references/shared-knowledge.md) · [Browse Blueprints](skills/rigger/references/blueprints.md)

## Does the next run actually improve?

![A paid order for 12 custom shirts changed from Pack to Proof first after owner feedback.](assets/proof.svg)

In a synthetic print-shop study, an owner required a proof for paid custom orders of 12 or more shirts. Fresh sessions reviewing the same six orders went from **four correct labels to six** with that decision. An unrelated errand stayed unchanged. Revoking the rule removed it from the next review.

[Replay the study](examples/learning-study/README.md) · [Inspect the saved answers](examples/learning-study/observed.json)

## Where would you use it?

| Workflow | What changes on the next run |
| --- | --- |
| <img src="examples/workflows/shop.svg" width="116" alt="Shirt and proof sheet"> | [Print shop](examples/workflows/README.md#print-shop) · Route large custom orders to proof. **Replay** |
| <img src="examples/workflows/garden.svg" width="116" alt="Seedling and thermometer"> | [Garden care](examples/workflows/README.md#garden-care) · Explain which reading is stale. **Replay** |
| <img src="examples/workflows/brand.svg" width="116" alt="Wordmark and swatches"> | [Brand launch](examples/workflows/README.md#brand-launch) · Find drafts that still use the old name. **Concept** |
| <img src="examples/workflows/search.svg" width="116" alt="Magnifier over a source"> | [SEO and GEO](examples/workflows/README.md#search-visibility) · Put pickup terms beside the answer. **Concept** |
| <img src="examples/workflows/social.svg" width="116" alt="Phone and envelope"> | [Social campaign](examples/workflows/README.md#social-campaign) · Tailor one brief to three channels. **Concept** |
| <img src="examples/workflows/components.svg" width="116" alt="Button spacing measurement"> | [Design systems](examples/workflows/README.md#design-systems) · Catch missing visual evidence. **Replay** |
| <img src="examples/workflows/maintenance.svg" width="116" alt="Two independent checkouts"> | [Repository maintenance](examples/workflows/README.md#repository-maintenance) · Require test results per repository. **Concept** |

## Take it further

- **Pick up where you left off.** Keep the run ID and ask Rigger to resume it in a fresh chat. [How private checkpoints work](skills/rigger/references/ordinary-tasks.md)
- **Verify a result.** Ask for the evidence behind each claim and what still needs checking. [Follow a real bug fix from failing test to handoff](examples/click/README.md)
- **Build a team around your work.** [Connect trusted sources](skills/rigger/references/source-bindings.md), [reuse a specialist](skills/rigger/references/specialist-memory.md) or [contribute a Blueprint](CONTRIBUTING.md).

[Detailed walkthrough](docs/walkthrough.md) · [Core 1.x compatibility](docs/compatibility.md) · [Updates and rollback](docs/updates.md) · [Releases](https://github.com/granteagon/rigger/releases)
