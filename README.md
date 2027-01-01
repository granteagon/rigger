# Rigger

**Stop correcting the same mistake.** Rigger is a skill for your AI assistant. It gives your other skills memory, process and teamwork. Approve a correction once and the team can check for it on the next job.

[Install Rigger](docs/install.md) · [Try an example](#getting-started) · [Contribute a Blueprint](CONTRIBUTING.md)

A **Blueprint** describes a job, the skills it needs and how to check the result. [Browse the starters](skills/rigger/references/starters.md) or [try Content Team](skills/rigger/references/starters.md#content-team).

## Getting started

A shop sends customers a proof before packing a paid custom order of 12 shirts or more. Will a new chat remember?

- **Without Rigger’s saved rule**, a fresh agent packed the 12- and 18-shirt orders.
- **With Rigger**, a second agent flagged both for proof. Both agents packed the 11-shirt order and held the unpaid one.

These were six **simulated** orders. Rigger is not a black box. [Inspect the saved answers](examples/learning-study/observed.json) or [replay the comparison](examples/learning-study/README.md).

### Try it on your first posts

Give the Social Media Team one brief for X and LinkedIn. You can [try an edit in the browser](https://granteagon.github.io/rigger/guide/#results) or install Rigger across projects. For the command below, you need a supported assistant, Node.js with npx and Python 3.9 or later.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

Select your assistant if prompted. Open a fresh chat. Attach a brand guide or a post you like and describe what you’re promoting.

**Codex**

```text
$rigger Build me a social media team that sounds like my brand. Keep going until my first posts are ready to review.
```

**Claude Code**

```text
/rigger Build me a social media team that sounds like my brand. Keep going until my first posts are ready to review.
```

Want Rigger to join a new chat without typing its name? [Connect your assistant](docs/install.md#optional-reminders), choose Project mode and [test a fresh chat](docs/install.md#verify-each-connection). You approve each connection separately.

You decide what goes live. In the same chat, try “Shorten the LinkedIn post. Keep the link.” By default, you can ask for edits without typing Rigger’s name again. [Pause Rigger or choose when it joins in](docs/install.md#activation).

For an offline test, [try Solo Founder](docs/walkthrough.md#what-needs-my-attention) and [trace a hold to the test report](docs/walkthrough.md#why-was-the-search-update-on-hold).

## Who’s Rigger for?

- **Developers** can catch a checkout button that disappears on phones.
- **Solo founders** can [try a price change](https://granteagon.github.io/rigger/#demo) and see which customers need a reply.
- **Farmers** can decide which beds need frost covers.
- **3D printing** teams can check fit before a long print.
- **Shop owners** can coordinate proofs and pickup.
- **Teachers** can trace results to lab notes.

<details>
<summary>Explore 11 workflows and see which ones you can replay</summary>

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

</details>

## How it works

A skill supplies instructions. Rigger stores your approved decisions separately and leaves the skill unchanged. Calling the skill directly skips that memory.

Our [Content and Design team](site/content.md) uses Rigger’s voice guide here. We can reuse the writing skill elsewhere without carrying that voice over. [See where decisions live](docs/walkthrough.md#where-does-a-skills-memory-live).

## What’s a factory?

A factory groups the skills, sources and checks for a recurring job. Ask `$rigger structure` to see yours.

### Layered factories and shared memory

A workspace connects factories. You choose which jobs can read each decision. In the [pricing demo](https://granteagon.github.io/rigger/guide/disciplines/), five reviews use the same skill. The budget review never receives the price.

### Share a lesson with your team

Ask `$rigger share` to prepare local changes. Approve each lesson, review the files and commit them. Teammates can use those checks in [team mode](skills/rigger/references/factory-lifecycle.md#share-with-the-team). Conversations and run histories stay private.

## On another machine

Use the [same install command](docs/install.md#with-the-skills-cli), then [check the version](docs/install.md#check-the-installation) in a fresh chat. Try `$rigger assignments` in Codex or `/rigger assignments` in Claude Code or Cursor. [Private records and schedules](docs/install.md#on-a-second-machine) stay on the original machine.

## More help

[Website](https://granteagon.github.io/rigger/) · [Documentation](https://granteagon.github.io/rigger/guide/) · [Examples](https://granteagon.github.io/rigger/#examples) · [Updates and recovery](docs/updates.md) · [Releases](https://github.com/granteagon/rigger/releases)

## License

Rigger is available under the [MIT License](LICENSE). Prompt Panic includes [third-party fonts](prototypes/prompt-panic/FONTS.txt) and [sound credits](prototypes/prompt-panic/README.md).
