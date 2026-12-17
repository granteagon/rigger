# Rigger

**Teach your agent a workflow once. Let the next run use what you approved.**

![A paid order for 12 custom shirts changed from Pack to Proof first after owner feedback.](assets/proof.svg)

A print shop’s packing skill checked payment but missed a proof requirement. The owner approved one rule for packing. **Paid custom orders of 12 or more need a proof.** On the same six orders, the draft went from four correct labels to six. An unrelated errand stayed unchanged.

[Replay the synthetic study](examples/learning-study/README.md) · [See the original inputs and outputs](examples/learning-study/observed.json)

## Getting started

Install the skill with Node.js and `npx`. Select your agent when prompted.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

Open a fresh chat and paste this. The offline example uses Python 3.9+ and needs no accounts or project files.

```text
$rigger Run the garden example offline. Show both drafts and explain each hold. Save nothing.
```

Look for a proposal to cover the east seedlings, a request for a fresh west reading and a greenhouse above the 4 °C threshold. The example simulates feedback and cannot operate equipment.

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

## Start small

Give Rigger a task and a source you trust. Group workflows into a factory when they share an owner. Split them when the people, evidence or permissions differ. A shared skill grants no extra access.

[Installation](docs/install.md) · [Workflow walkthrough](docs/walkthrough.md) · [Offline starters](skills/rigger/references/starters.md) · [Updates and rollback](docs/updates.md) · [Releases](https://github.com/granteagon/rigger/releases)

**Building something different?** [Contribute a Blueprint](CONTRIBUTING.md) with a synthetic example others can try. [Core 1.0 compatibility](docs/compatibility.md) is a release candidate.
