# Seven ways a workflow can learn

Sometimes the most useful thing an assistant can tell you is which part of the job still needs you. Here are seven examples, from a print order that needs a second look to a software update that’s only half finished.

**Replay** means you can inspect a recorded trial or run a sample with fictional data. **Concept** means the story is illustrative. The links show how the underlying parts work. None of these examples uses a live account.

## Print shop

![A folded shirt and a proof sheet stamped for review](shop.svg)

**Replay** · [Compare packing trials p0 and p1](../learning-study/README.md)

### What changes when you order one more shirt?

Eleven custom shirts can go straight to packing. Order twelve and the printer wants to see a proof first. Both orders are paid.

The first packing list missed that distinction. Order B, exactly twelve shirts, went straight to the packing queue. The owner had explained the rule while reviewing a different order for fifteen.

Once the owner approved that rule for packing, a fresh review held the orders for twelve and eighteen shirts until the printer could check the proofs. The order for eleven stayed on the list. The unpaid one stayed on hold.

That middle result matters. Sending every custom order to the printer would have caught the mistake too, at the cost of reviewing work that was already good to go. The printer still decides when to release each held order.

## Garden care

![A seedling under a frost alert beside a thermometer](garden.svg)

**Replay** · [Run the offline garden starter](../../skills/rigger/references/starters.md)

### Which seedlings need a cover tonight?

There’s frost in the forecast. The east bed reads 3 °C. In this garden, the rule is to cover seedlings at or below 4 °C, so start there.

The first recommendation said to wait on both the west bed and the greenhouse. That left the gardener with a problem. Was it warm enough to leave them alone, or was something wrong with the readings?

The gardener asked for a reason beside each hold. The greenhouse was at 8 °C. The west sensor’s last reading was three hours old, well past the thirty minutes the guide allows. Leave the greenhouse alone and check the west bed again.

The example leaves the decision to you. It has no connection to your garden equipment.

## Brand launch

![A new wordmark sketched beside two color swatches](brand.svg)

**Concept** · [Try the shared naming decision](../../skills/rigger/references/shared-knowledge.md#brand-change-example)

### We changed the name. What still says Juniper Lane?

You’ve settled on Willow Arc. The new sign looks great. The social profile still has the old name, and the homepage draft was approved last week.

A search for Juniper Lane will find the words. It won’t tell you which drafts relied on the old decision. Rigger can flag the web and social runs that used it when you approve the new name for those two jobs.

That gives the designer a useful place to start. Try the full name on the sign and a WA monogram in the profile image at 32 pixels. Keep the naming discussion private. Review the artwork before either change goes live.

## Search visibility

![A magnifier checking a short answer against a source page](search.svg)

**Concept** · [Explore how to check a source](../../skills/rigger/references/ordinary-tasks.md)

### If I order Friday morning, can I pick it up Monday?

“Fast pickup” sounds good until you need an answer. The shop takes two business days for orders placed by noon. The cutoff is halfway down the page, below the products.

Put the answer beside the order button. “Order by noon Friday for Tuesday pickup, assuming there’s no holiday.” Link the policy there so a customer can check it.

For the next page, ask the reviewer to try the same question with a holiday on Monday. Have the shop confirm the calendar before publishing. A useful answer is something we can check directly. Search rankings are a separate question.

## Social campaign

![One campaign notice adapted for a phone and a newsletter](social.svg)

**Concept** · [See how to pass work between teams](../../skills/rigger/references/workspaces.md)

### Six seats left. As of when?

You’ve written a Saturday workshop invitation for the newsletter. By the time the Instagram post goes out, half those seats might be gone.

The first drafts repeated the same invitation everywhere. The organizer kept one check for all three channels. Confirm the seat count just before scheduling.

Everything else can suit the audience. Show the finished print on Instagram and put the booking link in the profile. On LinkedIn, explain the technique people will learn. Give returning students a short email with a way to reserve a place.

Until someone checks the booking page, leave the number out. The organizer still chooses the audience, timing and budget.

## Design systems

![A spacing measurement between two states of a button](components.svg)

**Replay** · [Inspect the component reviews c0 and c1](../learning-study/README.md)

### The tests passed. Did the button move?

A spacing token changed. The build passed. The reviewer marked the change ready without seeing the button.

The designer wanted a screenshot whenever a passing change touched a design token. On the next review, that rule sent two changes, B and E, back for a visual check. A typo in the documentation could go ahead. The change with a failing test still needed a fix.

The trial measures which changes got a second look. To find out whether the button moved, a designer still needs to compare the rendered states with the design. A maintainer decides what to merge.

## Repository maintenance

![Two separate repository branches with independent check marks](maintenance.svg)

**Concept** · [Inspect the two-repository test](../../tests/test_workspace.py)

### One update, two repositories, one test result

“Updated” was technically true. Both lockfiles changed. Only the web app finished its tests.

The maintainers asked for the revision, the dependency change and the test result together for each repository. That made the next decision straightforward.

The web app at revision A passed and is ready for its owner to review. The worker at revision B timed out. Rerun the worker’s tests before asking its maintainer to merge. There’s no reason to rerun the web suite just to find out what happened to the worker.
