# Seven ways a workflow can learn

Start with one job and a source you trust. Ask a skill to draft something you can inspect. A correction stays in that run until an owner approves the lesson and who can use it. Split workflows when the evidence, readers or person who can say yes changes.

All records below are synthetic. **Replay** identifies recorded agent output or a runnable fixture. **Concept** means the drafts and approvals are illustrative. The linked mechanics can be tried separately. No live services are connected.

## Print shop

![A folded shirt and a proof sheet stamped for review](shop.svg)

**Replay** · [Compare packing trials p0 and p1](../learning-study/README.md)

- **Input** — Order B is paid. It calls for 12 custom shirts. The packing skill checks payment, print type and quantity.
- **First pass** — Pack B. The draft treats it like an ordinary paid order.
- **Approved feedback** — After reviewing a 15-shirt order, the owner requires a proof for paid custom orders of 12 or more. Only packing gets this rule.
- **Next pass** — Send B and the 18-shirt order E to proof. Pack the 11-shirt order. Keep the unpaid order on hold.
- **Your call** — The printer signs off on artwork and releases the shipment. A proof request authorizes neither.

## Garden care

![A seedling under a frost alert beside a thermometer](garden.svg)

**Replay** · [Run the offline garden starter](../../skills/rigger/references/starters.md)

- **Input** — Frost is forecast. The garden skill checks readings against 4 °C and a 30-minute freshness limit.
- **First pass** — Cover the east seedlings. Hold the west bed and greenhouse.
- **Approved feedback** — The simulated gardener asks for a reason beside each hold in this example.
- **Next pass** — East is at 3 °C. Request a new west reading because it is three hours old. The greenhouse is at 8 °C, above the threshold.
- **Your call** — The gardener decides whether to act. The example cannot switch on equipment.

## Brand launch

![A new wordmark sketched beside two color swatches](brand.svg)

**Concept** · [Try the shared naming decision](../../skills/rigger/references/shared-knowledge.md#brand-change-example)

- **Input** — A naming brief, a sign mockup and a square profile image go to the identity team.
- **First pass** — Web and social drafts use Juniper Lane. Its wide lettering crowds the avatar.
- **Approved feedback** — The owner approves Willow Arc for web and social. The designer asks for a compact mark at avatar size.
- **Next pass** — Flag both old drafts. Show Willow Arc on the sign and test a WA monogram at 32 pixels. Search receives no private naming notes.
- **Your call** — Design signs off on the mark. The owner approves publication and any wider sharing separately.

## Search visibility

![A magnifier checking a short answer against a source page](search.svg)

**Concept** · [Explore source checks in an ordinary task](../../skills/rigger/references/ordinary-tasks.md)

- **Input** — A shop policy says orders placed by noon take two business days. A customer asks when a Friday morning order will be ready.
- **First pass** — The draft says “Fast pickup” in the title and buries the cutoff below the product grid.
- **Approved feedback** — The editor asks the SEO and GEO reviewer to quote the cutoff beside the answer and link the current policy.
- **Next pass** — “Order before noon Friday for Tuesday pickup, assuming no holidays.” The draft links the policy and flags the holiday calendar for review.
- **Your call** — Operations verifies dates and the editor approves publishing. Rankings and AI citations are separate observations.

## Social campaign

![One campaign notice adapted for a phone and a newsletter](social.svg)

**Concept** · [See how explicit handoffs work](../../skills/rigger/references/workspaces.md)

- **Input** — A workshop brief lists six seats, a Saturday session and an approved booking page.
- **First pass** — The campaign skill drafts the same long invitation for Instagram, LinkedIn and email.
- **Approved feedback** — The organizer wants one action per channel and a fresh capacity check before scheduling.
- **Next pass** — Instagram opens with the finished print and points to the profile link. LinkedIn leads with the technique and links to booking. Email asks past attendees to reserve a seat. All three wait for a count.
- **Your call** — The organizer confirms seats and approves each audience, send time and spend.

## Design systems

![A spacing measurement between two states of a button](components.svg)

**Replay** · [Inspect the token review in c0 and c1](../learning-study/README.md)

- **Input** — Start with a design frame and documented spacing token. Build the button states and compare screenshots with the frame. The recorded trial begins at review, with passing checks and a renamed token but no screenshot for B.
- **First pass** — Mark B ready on the strength of the automated checks.
- **Approved feedback** — A designer requires visual review for any passing token change without a screenshot.
- **Next pass** — Route B and E to visual review. Request before and after images. The documentation typo stays ready and the failing change goes back for a fix.
- **Your call** — A designer checks the rendered states and a maintainer approves merge. The replay measures routing only.

## Repository maintenance

![Two separate repository branches with independent check marks](maintenance.svg)

**Concept** · [Inspect the two-checkout routing test](../../tests/test_workspace.py)

- **Input** — A dependency inventory names two repositories. The maintenance skill reads each lockfile, target revision and test command.
- **First pass** — One summary says “updated” after only the web suite passes.
- **Approved feedback** — Maintainers require a revision, dependency change and test result for each checkout. A green neighbor cannot clear a missing result.
- **Next pass** — Web at revision A has a lockfile diff and passing tests. Worker at revision B has a diff but its suite timed out. Hold Worker and request a rerun.
- **Your call** — Each repository owner reviews its own diff and checks before merging. Design sign-off from the component workflow grants no merge rights here.
