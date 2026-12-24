# Rigger

**Stop correcting the same mistake.**

**Rigger gives your AI skills memory, process and teamwork.**

Rigger is a skill for your AI assistant. It coordinates the skills you already use, checks their work and remembers the fixes you approve.

[Get started](#getting-started) · [Website](https://granteagon.github.io/rigger/) · [Play Prompt Panic](https://granteagon.github.io/rigger/#prompt-panic) · [Documentation](https://granteagon.github.io/rigger/guide/) · [Explore the examples](https://granteagon.github.io/rigger/#examples)

## One price change, from request to checkout

> Raise the Pro plan to $29.99 a month.

The pricing page says $29.99. The welcome email still sends customers to the $19 checkout.

**Rigger is not a black box.** You can see why the team checked that email and what still needs your call.

- **Your last launch.** You approved a check to follow every signup link to checkout.
- **The welcome email.** QA flags the old price. Engineering fixes the link.
- **The billing records.** Fourteen people started trials at $19. Should they keep that price or agree to $29.99 first?

Your answer sets both the billing terms and the reply Support sends. After you approve the release, QA checks the website, app and email again.

[Try both choices in the demo](https://granteagon.github.io/rigger/#demo). This simulation assumes a team with access to the store and release tools. [See the test for both choices](tests/test_demo.cjs).

## Who’s Rigger for?

- **Developers** roll out a shared design across three apps and catch a checkout button that disappears on phones.
- **Solo founders** take a price change from checkout to customer support.
- **Farmers** plan for a freeze, from [which beds need covers](examples/workflows/README.md#garden-care) to who can get there before dark.
- **3D printing enthusiasts** [check the fit](examples/workflows/README.md#3d-printing) before committing to a 200-piece order.
- **Shop owners** coordinate proofs, production and pickup for a festival order.
- **Teachers** help a class trace each science fair result back to its lab notes.

## Getting started

The Blueprint Review Board found 13 Examples you can try offline and two Experimental workflows rooted in real work. [See how ratings work](skills/rigger/references/blueprint-review.md).

[Browse all Blueprints](skills/rigger/references/starters.md) · [Try Content Team](skills/rigger/references/starters.md#content-team)

### One brief. Your first social posts.

**Without Rigger**, you pick the skills, connect your tools and brief Strategy, Brand, Marketing, Ad Production and Social Media. Change the angle and you’re back in every chat.

**With Rigger**, you give the team one brief. Your specialists share the brand guide, check the facts and write for each channel.

We adapted these two drafts from *Teach It Once*, Rigger’s first campaign.

**X**

> 11 custom shirts? Pack them. 12? Send a proof first.
>
> We taught our AI that rule, then opened a fresh chat. It got all six simulated orders right.

**LinkedIn**

> Would your AI remember a correction tomorrow?
>
> Our simulated print shop needed proofs for large custom orders. In a fresh chat, the assistant missed two. With the rule we’d approved, it caught both.

[Try one edit across both posts](https://granteagon.github.io/rigger/guide/#results) · [See how the team made them](docs/walkthrough.md#your-first-social-posts)

You’ll need a skill-capable assistant, Node.js with npx and Python 3.9 or later. [Choose a client](docs/install.md).

**1. Install Rigger** in your terminal. Choose your assistant if prompted.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

**2. Give Rigger your brief.** Attach a brand guide or a post you like and tell Rigger what you’re promoting.

**Codex**

```text
$rigger Build me a social media team that sounds like my brand. Keep going until my first posts are ready to review.
```

**Claude Code**

```text
/rigger Build me a social media team that sounds like my brand. Keep going until my first posts are ready to review.
```

You decide what goes live. Prefer a built-in example? [Try Solo Founder offline](docs/walkthrough.md#what-needs-my-attention) and [trace a decision to the test report](docs/walkthrough.md#why-was-the-search-update-on-hold).

## How it works

- **Memory.** Approve a check once. Rigger brings it back when the next job needs it, even in a fresh chat.
- **Process.** Your assistant follows the agreed steps, checks the result and brings you the decisions that need your judgment.
- **Teamwork.** The writer, reviewer and release team can use the same approved price without asking you to repeat it.

## Can a new agent use yesterday’s correction?

A print shop owner corrected one order. Paid custom orders of 12 shirts or more need a proof before packing. Two fresh agents sorted the same six simulated orders.

| Custom orders | Without the saved rule | With the saved rule |
| --- | --- | --- |
| 11 paid shirts | Pack | Pack |
| 12 and 18 paid shirts | Pack both | **Send both for proof** |
| 20 unpaid shirts | Hold | Hold |

Both agents also packed the two standard orders. Only the two orders that needed proofs changed.

[Replay the study](examples/learning-study/README.md) · [Inspect the saved answers](examples/learning-study/observed.json)

## Keep your skills. Give them memory.

A skill gives your assistant instructions. Rigger stores approved decisions separately and leaves the skill unchanged. Calling the skill directly won’t automatically load those decisions.

### How we use Rigger to write about Rigger

An early draft of our guide said “Fixing a draft changes that draft.” It didn’t tell you how to make the fix stick. [See the edit](https://granteagon.github.io/rigger/guide/learning/#editorial).

Content and [Design](site/design.md) read the request separately, then agree on [one brief](site/content.md#one-brief-for-content-and-design). Our editor uses [Humanizer](site/content.md#the-final-edit) for a last read before Design checks the layout. Rigger supplies [our voice guide](site/voice.md) for the website, README and docs. We can reuse the same skills on another project without carrying that voice over.

[See the five reviews](site/content.md#five-reviews-for-every-draft) · [Inspect the Content and Design workflows](site/content.json) · [See where decisions live](docs/walkthrough.md#where-does-a-skills-memory-live)

## Tell the whole team once

Share a decision with the jobs that need it. The original conversation stays private. Change or withdraw the decision and Rigger can show you which drafts need another look. [Test who receives it](site/README.md#edit-and-test-the-guides).

## What’s a factory?

A **factory** brings together the skills, sources and checks for recurring work. If a different person owns the approvals for another job, you can give that job its own factory.

### Layered factories and shared memory

Group related factories under a **discipline**. Use a **workspace** to connect them. You choose which workflows can use each decision. Sharing a rule leaves the original conversation private.

In the [price change example](site/launch.json), five jobs use one review skill to check the same offer. The budget review never receives the price. [Compare the reviews](https://granteagon.github.io/rigger/guide/disciplines/).

Ask `$rigger structure` to inspect your setup. [Explore a workspace](skills/rigger/references/workspaces.md) · [Share a decision](skills/rigger/references/shared-knowledge.md)

### Share a lesson with your team

Use `$rigger share` to prepare a local change. Approve each lesson for the team. Review and commit the files. Teammates can use the checks when they pull the change and use the team factory. Private conversations and run histories stay local.

[Team setup and sharing](skills/rigger/references/factory-lifecycle.md#share-with-the-team) · [Choose who sees each decision](skills/rigger/references/shared-knowledge.md)

## You can also use Rigger for…

Try `$rigger Walk me through the offline marketing example. What changed in the second draft?` [Check the sample data](skills/rigger/fixtures/marketing.json).

| Workflow | What you can improve |
| --- | --- |
| <img src="examples/workflows/components.svg" width="116" alt="Button spacing measurement"> | [Design systems](examples/workflows/README.md#design-systems) · Catch visual regressions before you merge. **Replay** |
| <img src="examples/workflows/brand.svg" width="116" alt="Wordmark and swatches"> | [Brand launch](examples/workflows/README.md#brand-launch) · Keep your brand consistent across channels. **Concept** |
| <img src="examples/workflows/garden.svg" width="116" alt="Seedling and thermometer"> | [Garden care](examples/workflows/README.md#garden-care) · Protect seedlings with timely frost checks. **Replay** |
| <img src="examples/workflows/printer.svg" width="116" alt="Printer and test piece"> | [3D printing](examples/workflows/README.md#3d-printing) · Check the fit before you spend six hours printing. **Concept** |
| <img src="examples/workflows/network.svg" width="116" alt="Router and screens"> | [Home network](examples/workflows/README.md#home-network) · Find the pattern behind movie night dropouts. **Concept** |
| <img src="examples/workflows/shop.svg" width="116" alt="Shirt and proof sheet"> | [Print shop](examples/workflows/README.md#print-shop) · Fulfill orders more reliably with learning loops. **Replay** |
| <img src="examples/workflows/social.svg" width="116" alt="Phone and envelope"> | [Social campaign](examples/workflows/README.md#social-campaign) · Keep every campaign in sync with bookings. **Concept** |
| <img src="examples/workflows/lab.svg" width="116" alt="Pendulum and stopwatch"> | [Physics lab](examples/workflows/README.md#physics-lab) · Catch a counting error before it becomes a discovery. **Concept** |
| <img src="examples/workflows/search.svg" width="116" alt="Magnifier over a source"> | [SEO and GEO](examples/workflows/README.md#search-visibility) · Give customers clear answers before they order. **Concept** |
| <img src="examples/workflows/maintenance.svg" width="116" alt="Two independent checkouts"> | [Repository maintenance](examples/workflows/README.md#repository-maintenance) · Verify dependency updates across repositories. **Concept** |
| <img src="examples/workflows/house.svg" width="116" alt="House and water sensor"> | [Whole-house monitoring](examples/workflows/README.md#whole-house-monitoring) · Catch a silent leak sensor before you leave town. **Concept** |

## Take it further

- **Pick up where you left off.** Keep the run ID and ask Rigger to resume it in a fresh chat. [How private checkpoints work](skills/rigger/references/ordinary-tasks.md)
- **Verify a result.** Compare the result with the evidence from each step. [Follow a real bug fix from failing test to handoff](examples/click/README.md)
- **Build a team around your work.** [Connect trusted sources](skills/rigger/references/source-bindings.md), [reuse a specialist](skills/rigger/references/specialist-memory.md) or [contribute a Blueprint](CONTRIBUTING.md).

[Detailed walkthrough](docs/walkthrough.md) · [Core 1.x compatibility](docs/compatibility.md) · [Updates and rollback](docs/updates.md) · [Releases](https://github.com/granteagon/rigger/releases)

## License

Rigger is available under the [MIT License](LICENSE). Prompt Panic includes [third-party fonts](prototypes/prompt-panic/FONTS.txt) and [sound credits](prototypes/prompt-panic/README.md).
