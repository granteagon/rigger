# Rigger

**Rigger is a skill that helps your AI work like a team.** Connect the skills you already use, check their work against sources you trust, and decide which corrections they should remember.

If you’ve ever fixed the same mistake in three different chats, start here.

## Getting started

You have time to follow up on one campaign. Which would you pick, and why? Try it with sample data. You’ll need an AI assistant that supports skills, Node.js with `npx`, and Python 3.9 or newer.

**1. Install Rigger** in your terminal. Choose your assistant if prompted.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

**2. Open a fresh chat** and paste this.

```text
$rigger Run the marketing example offline. Show both drafts and explain what changed. Save nothing.
```

Both drafts recommend the workshop invitation. **The difference is what you learn about the campaign that didn’t make the cut.** The first draft puts the product update on hold. After a request to explain each hold, the second tells you it got three qualified replies and needed five.

The example simulates that feedback. It saves no rule, contacts no one and spends nothing.

[Installation help](docs/install.md) · [Try the garden example](skills/rigger/references/starters.md) · [See the sample data](skills/rigger/fixtures/marketing.json)

## I moved the workshop to Sunday. Where else did I say Saturday?

You fixed the booking page. Then you remembered the email scheduled for tonight.

Try this in a fresh chat. Everything your assistant needs for the first review is in the prompt.

> $rigger The workshop moved to Sunday. The booking page says “See you Sunday.” The reminder says “Doors open Saturday at 10.” I haven’t supplied the social post. Fix only what’s wrong and tell me what you couldn’t check. Don’t send anything.

| Draft | What a careful review should tell you |
| --- | --- |
| Booking page | Already correct. Leave it alone. |
| Email | Change one word. “Doors open **Sunday** at 10.” |
| Social post | Still unchecked. Ask for the draft. |

That last row is easy to miss. “Everything I saw was correct” and “I checked everything” mean very different things.

## What happens the next time the date changes?

You could paste the same instructions into every chat. With Rigger, you can keep the part that worked.

- **Reuse a skill.** Give the same date check to the people writing the page, email and social post. Your existing writing skill can still handle the wording.
- **Share a decision.** In a workspace, approve Sunday as the date for those three jobs. If the date changes again, see which saved runs used the earlier decision.
- **Close the learning loop.** If the review missed the social post, propose a check for missing drafts. Choose who should use it, then try it on another event. The next workshop might be on a Tuesday.

One assistant can do all three jobs. Ask to see the instructions, sources, edits and open questions. [How skills fit together](skills/rigger/references/specialist-memory.md) · [How a decision travels](skills/rigger/references/shared-knowledge.md)

## What’s a factory?

A **factory** is the way you do a recurring job, written down so your AI can follow it. Your first one might review workshop announcements. It can grow as the work does.

| When you need to… | Use |
| --- | --- |
| Review next month’s workshop | A new **run**, one attempt at the job |
| Check registrations against the guest list | A separate **workflow**, the steps for one job |
| Keep ad spending under a different person’s control | A separate **factory** with its own owner and permissions |
| Group your ad and content factories under Marketing | A **discipline** |
| Pass reviewed work between Marketing and Sales | A **workspace** with an explicit handoff |
| Try someone else’s approach | A **Blueprint**, a template you can preview and adapt |

Ask `$rigger structure` to see how your current work fits together. [Explore a layered workspace](skills/rigger/references/workspaces.md) · [Share a decision](skills/rigger/references/shared-knowledge.md) · [Browse Blueprints](skills/rigger/references/blueprints.md)

## Did the next run catch the mistake?

![A paid order for 12 custom shirts changed from Pack to Proof first after owner feedback.](assets/proof.svg)

In a synthetic print-shop study, an owner required a proof for paid custom orders of 12 or more shirts. Fresh sessions reviewing the same six orders went from **four correct labels to six** with that decision. All four unrelated errands stayed correct. Revoking the rule removed it from the next review.

[Replay the study](examples/learning-study/README.md) · [Inspect the saved answers](examples/learning-study/observed.json)

## What would you ask your team to check?

| Workflow | Question to try |
| --- | --- |
| <img src="examples/workflows/shop.svg" width="116" alt="Shirt and proof sheet"> | [Print shop](examples/workflows/README.md#print-shop) · Why can eleven shirts go straight to packing while twelve need a proof? **Replay** |
| <img src="examples/workflows/garden.svg" width="116" alt="Seedling and thermometer"> | [Garden care](examples/workflows/README.md#garden-care) · Which seedlings need a cover tonight? **Replay** |
| <img src="examples/workflows/brand.svg" width="116" alt="Wordmark and swatches"> | [Brand launch](examples/workflows/README.md#brand-launch) · We changed the name. What still says Juniper Lane? **Concept** |
| <img src="examples/workflows/search.svg" width="116" alt="Magnifier over a source"> | [SEO and GEO](examples/workflows/README.md#search-visibility) · If I order on Friday, can I pick it up Monday? **Concept** |
| <img src="examples/workflows/social.svg" width="116" alt="Phone and envelope"> | [Social campaign](examples/workflows/README.md#social-campaign) · Six seats left. As of when? **Concept** |
| <img src="examples/workflows/components.svg" width="116" alt="Button spacing measurement"> | [Design systems](examples/workflows/README.md#design-systems) · The tests passed. Did the button move? **Replay** |
| <img src="examples/workflows/maintenance.svg" width="116" alt="Two independent checkouts"> | [Repository maintenance](examples/workflows/README.md#repository-maintenance) · Both lockfiles changed. Which tests actually ran? **Concept** |

## How we use Rigger to write about Rigger

An early version of our examples read like test reports. Every story had the same five headings. We kept the evidence and gave the writer room to tell the story.

Our website, guides and README now share a [trial voice](site/voice.md). A separate reviewer checks what we can prove. [Explore the Content discipline](site/content.md) or [inspect the workspace definition](site/content.json).

## Take it further

- **Pick up where you left off.** Keep the run ID and ask Rigger to resume it in a fresh chat. [How private checkpoints work](skills/rigger/references/ordinary-tasks.md)
- **Verify a result.** Ask for the evidence behind each claim and what still needs checking. [Follow a real bug fix from failing test to handoff](examples/click/README.md)
- **Build a team around your work.** [Connect trusted sources](skills/rigger/references/source-bindings.md), [reuse a specialist](skills/rigger/references/specialist-memory.md) or [contribute a Blueprint](CONTRIBUTING.md).

[Detailed walkthrough](docs/walkthrough.md) · [Core 1.x compatibility](docs/compatibility.md) · [Updates and rollback](docs/updates.md) · [Releases](https://github.com/granteagon/rigger/releases)
