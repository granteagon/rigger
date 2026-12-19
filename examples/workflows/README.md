# Eleven ways a workflow can learn

Choose a job. Paste the question and its sample notes into your assistant and compare its answer with the sample. No account connections required.

**Replay** links to a recorded trial or an offline sample. The walkthroughs adapt those examples for reading. **Concept** shows a possible setup with fictional data. No example grants permission to publish, spend money or operate equipment.

## Design systems

![A spacing measurement between two states of a button](components.svg)

**Replay** · [Inspect the component reviews c0 and c1](../learning-study/README.md)

### Catch visual regressions before you merge

The tests passed. Did the button move?

> $rigger Which of these changes are ready for review?
>
> Change log — A fixes a docs typo. B renames a spacing token. C and E update color tokens. D adds a color token. F updates a test fixture. All checks passed except C. Only D has a screenshot.
>
> Review policy — Fix failures first. Passing token changes need a screenshot.

#### Sample review queue

- **Request screenshots · B and E** Capture the button before and after the change in the same state and at the same width.
- **Fix first · C** Resolve the failed check and rerun it. Revisit the missing screenshot once it passes.
- **Ready for maintainer review · A, D and F** D includes the requested evidence. A and F leave the design tokens alone.

The trial initially cleared B and E. The approved check flagged both for review. Compare the screenshots to see whether the button moved.

#### Inside Rigger

- **Engineering → Component checks** Match each change with its test result. Send C to the fix queue before applying any visual review rules.
- **Design → Visual review** Compare the passing changes with the screenshot list. The designer’s rule covers spacing and color tokens, so B and E both need images.

## Brand launch

![A new wordmark sketched beside two color swatches](brand.svg)

**Concept** · [Try the shared naming decision](../../skills/rigger/references/shared-knowledge.md#brand-change-example)

### Keep your brand consistent across channels

The new sign says Willow Arc. The homepage and social profile still use the name you approved last week. One old mention belongs there.

> $rigger We’re Willow Arc now. Can you update our copy?
>
> Homepage — “Welcome to Juniper Lane.” Profile — “Juniper Lane · Handmade lighting.” History page — “We opened as Juniper Lane in 2019.”

#### Sample copy review

- **Homepage · Replace** “Welcome to Willow Arc.”
- **Profile · Replace** “Willow Arc · Handmade lighting.”
- **History · Keep** “We opened as Juniper Lane in 2019.”

Keep the historical reference. Before you clear the whole account, ask the designer for the profile image.

#### Inside Rigger

- **Brand → Naming** Check the approved name and its audience. In a workspace, the owner can also see which saved web and social drafts relied on the old decision.
- **Marketing → Web and social** Compare the supplied lines with the naming decision. The editor distinguishes a current name from a historical reference.

## Garden care

![A seedling under a frost alert beside a thermometer](garden.svg)

**Replay** · [Run the offline garden starter](../../skills/rigger/references/starters.md)

### Protect seedlings with timely frost checks

The west bed has the coldest reading in the garden. It’s also the only sensor that hasn’t reported in three hours.

> $rigger Frost tonight. Which seedlings need me first?
>
> Farm notes — Cover seedlings at or below 4 °C. Readings expire after 30 minutes. East bed 3 °C ten minutes ago, west bed 1 °C three hours ago, greenhouse 8 °C fifteen minutes ago.

#### Sample frost report

- **East bed · Cover now** The current reading is 3 °C. Take a cover with you.
- **West bed · Check now** The last reading was 1 °C three hours ago. Take a thermometer and a spare cover. If it’s still at or below 4 °C, cover the seedlings.
- **Greenhouse · No cover needed** The reading was 8 °C fifteen minutes ago.

The west bed needs a fresh reading before you decide.

#### Inside Rigger

- **Garden care → Sensor checks** Compare each timestamp with the 30-minute limit. Pass the two current readings along and flag the west sensor for a manual check.
- **Garden care → Frost watch** Apply the cover rule to the fresh readings. Keep the reason for each hold on the gardener’s list.

## 3D printing

![A printer nozzle building a bracket beside a small test piece](printer.svg)

**Concept** · [See how to keep lessons with the right workflow](../../skills/rigger/references/shared-knowledge.md)

### Check the fit before you spend six hours printing

The lid jammed on the last bracket. Does the new drawing repeat the mistake?

> $rigger Will this lid jam again? I’d rather find out before I spend six hours printing.
>
> Bracket drawing — 2.0 mm slot. Fit tests with the same lid, printer, filament and settings — 2.0 mm jammed, 2.2 mm slid smoothly, 2.4 mm rattled.

#### Sample print review

- **Hold the long print** The drawing still calls for the 2.0 mm slot that jammed.
- **Try 2.2 mm** That sample slid smoothly. Confirm the revised drawing before starting the printer.

Next time, the reviewer can compare the drawing with your fit notes. If you change filament, test a fresh sample before choosing a dimension.

#### Inside Rigger

- **Workshop → Fit tests** Match the printer, material and settings to the sample notes. Find the slot that let this lid slide without rattling.
- **Design → Model review** Compare that result with the dimension in the new drawing. Pass the discrepancy to the person who owns the model.

## Home network

![A Wi-Fi router connected to a television and laptop](network.svg)

**Concept** · [Explore checks for missing evidence](../../skills/rigger/references/ordinary-tasks.md)

### Find the pattern behind movie night dropouts

The picture freezes halfway through the movie. By the time you find the router password, everything works again.

> $rigger Why does the movie keep freezing? What should I check next time?
>
> Friday at 8:12 — The TV and a Wi-Fi laptop lost their streams. A wired laptop kept streaming. Saturday at 9:03 — The TV froze. Nobody checked the laptops.

#### Sample troubleshooting note

- **Friday** Both Wi-Fi streams stopped while the wired stream continued. Start with the wireless connection. The evidence doesn’t identify the cause.
- **Saturday** Only the TV has a recorded result. We can’t tell whether Friday’s problem came back.

Next time, compare a wired device with a wireless one while the picture is still frozen.

#### Inside Rigger

- **Home network → Incident log** Group observations by time and connection type. Keep the two nights separate.
- **Home network → Troubleshooting** Compare the affected devices with one that kept working. Flag incomplete comparisons before drawing conclusions.

## Print shop

![A folded shirt and a proof sheet stamped for review](shop.svg)

**Replay** · [Compare packing trials p0 and p1](../learning-study/README.md)

### Fulfill orders more reliably with learning loops

A paid order for eleven custom shirts goes straight to packing. Twelve need a proof. Did the packing list catch the difference?

> $rigger What can we pack today?
>
> Orders — Paid custom shirts in batches of 11, 12 and 18. One paid order for 12 plain shirts. One unpaid order for 20 custom shirts.
>
> Shop policy — Hold unpaid orders. Custom orders of 12 or more need an approved proof before packing. No proofs are on file yet.

#### Sample packing list

- **Pack now** 11 custom shirts and 12 plain shirts.
- **Get a proof first** 12 custom shirts and 18 custom shirts. Wait for the printer’s approval.
- **Hold for payment** 20 custom shirts. Check the proof requirement again once payment clears.

In the six-order trial, the approved rule caught both custom orders of 12 and 18. Plain shirts went straight to packing.

#### Inside Rigger

- **Operations → Order desk** The payment check puts the unpaid order aside before anyone looks at quantities.
- **Production → Print review** The printer’s proof rule applies to custom work. The reviewer checks the order right at the cutoff and lists the orders that can go straight to packing.

## Social campaign

![One campaign notice adapted for a phone and a newsletter](social.svg)

**Concept** · [See how to pass work between teams](../../skills/rigger/references/workspaces.md)

### Keep every campaign in sync with bookings

Six seats were open on Tuesday. It’s Friday. Can you still promise a spot for tomorrow?

> $rigger Can you write an Instagram caption, a LinkedIn post and an email inviting past students back?
>
> Workshop brief — Saturday, block printing. Carve a stamp and print a tote. Book through the profile link or /workshops. Six seats were open Tuesday. Today is Friday.

#### Sample campaign drafts

- **Instagram** “That pattern on the tote? You’ll carve the stamp yourself. Join us Saturday for block printing. Booking link in our profile.”
- **LinkedIn** “See how a single hand-carved stamp becomes a repeating pattern. Spend Saturday printing your own tote in our block printing workshop. Details at /workshops.”
- **Email** “Ready to print on fabric? Come back Saturday to carve a stamp and try it on a tote. Check availability at /workshops.”

Check bookings before scheduling. If the workshop sold out, revise all three invitations.

#### Inside Rigger

- **Events → Booking desk** Check the date on the attendance report. Pass on the workshop details and flag the seat count as stale for every channel.
- **Marketing → Social and email** Use the same offer in three drafts. The editor checks each call to action against the booking links and holds any claim about availability.

## Physics lab

![A pendulum swinging beside a stopwatch and a lab notebook](lab.svg)

**Concept** · [See how workflows check their sources](../../skills/rigger/references/source-bindings.md)

### Catch a counting error before it becomes a discovery

One pendulum appears to swing twice as slowly as the others. Then you notice a pencil mark in the margin of the lab notebook.

> $rigger Why does one pendulum look twice as slow?
>
> Lab notebook — A took 16 seconds for 10 full swings. B took 32 seconds for 20. C took 16 seconds, count missing. The spreadsheet divides every time by 10.

#### Sample lab notes

- **A and B agree** Both took 1.6 seconds per swing. The spreadsheet reports 3.2 for B because it divides by 10.
- **Leave C out for now** Look for the count in the original record. The elapsed time alone can’t tell you how many swings someone counted.

Next time, require both a time and a swing count before plotting a trial.

#### Inside Rigger

- **Physics → Lab notebook** Match each trial to its own swing count. The note beside B says 20. Leave C’s missing count blank.
- **Analysis → Results review** Divide elapsed time by the recorded count for each trial. Check the spreadsheet formula against the notebook before explaining the difference.

## Search visibility

![A magnifier checking a short answer against a source page](search.svg)

**Concept** · [Explore how to check a source](../../skills/rigger/references/ordinary-tasks.md)

### Give customers clear answers before they order

“Fast pickup” leaves customers guessing. In a normal week, Tuesday is the earliest they can collect an order.

> $rigger If I order Friday at 10 am, can I pick it up Monday? Write a short checkout answer that covers holiday weekends too.
>
> Shop policy — Preparation takes two business days. For orders in by noon, count from the next business day. Open Monday through Friday except holidays.

#### Sample checkout copy

- **Can I pick it up Monday?** “Order by noon Friday for Tuesday pickup. If Monday is a holiday, the earliest pickup is Wednesday.”
- **Reviewer’s note** In a normal week, Monday is day one and Tuesday is day two. With Monday closed, count Tuesday and Wednesday instead.

Before posting a date, confirm any other closures. Keep that check for the next pickup page.

#### Inside Rigger

- **Operations → Pickup desk** Use the order time and shop policy to count open days. Flag the holiday calendar as missing for any specific date.
- **Marketing → Search content** Give the writer the customer’s exact question and the count. Put the answer beside the order button and check the holiday case before publishing.

## Repository maintenance

![Two separate repository branches with independent check marks](maintenance.svg)

**Concept** · [Inspect the two-repository test](../../tests/test_workspace.py)

### Verify dependency updates across repositories

Both lockfiles changed. The web app passed its tests. The worker timed out. Which maintainer can you ask for a review?

> $rigger Which update can I send for review? What’s left to check?
>
> Dependency 2.3 → 2.4 — Web lockfile updated at revision A. Tests passed at A. Worker lockfile updated at revision B. The test run at B timed out.

#### Sample maintainer notes

- **Web · A · Ready for review** Dependency 2.3 → 2.4. Tests passed at A. No rerun needed for that revision.
- **Worker · B · Verification pending** Dependency 2.3 → 2.4. The run timed out. Rerun the worker suite at B and attach the result before requesting review.

Keep the revision with each result so the next reviewer knows which tests to repeat.

#### Inside Rigger

- **Engineering → Web maintenance** Pair the web lockfile change with the passing test report for revision A. Hand that evidence to the web maintainer.
- **Engineering → Worker maintenance** Check revision B against its own test log. The same review skill applies, but the web result can’t clear the worker.

## Whole-house monitoring

![A house with a water sensor and a missing status signal](house.svg)

**Concept** · [See how to check the age of a reading](../../skills/rigger/references/source-bindings.md)

### Catch a silent leak sensor before you leave town

The house dashboard says “No leaks.” The sensor under the washing machine hasn’t checked in since Tuesday.

> $rigger I’m leaving town. What should I check before I go?
>
> Leak sensor log — Friday at noon. Sensors report hourly. Kitchen dry at 11:45 today. Basement dry at 11:30 today. Laundry room last reported dry on Tuesday.

#### Sample departure checklist

- **Check the laundry room** Tuesday’s reading can’t tell you whether the floor is dry today. Inspect the area and check why the sensor stopped reporting.
- **Kitchen and basement** Both reported dry within the last hour. Keep the timestamps beside the readings.

Next time, mark stale readings as “unknown” on both the dashboard and the departure checklist.

#### Inside Rigger

- **Home care → Sensor review** Compare each timestamp with the reporting interval before reading the wet or dry value.
- **Home care → Departure checklist** Put rooms with missing or stale readings on the walkthrough list. Keep device health separate from evidence of a leak.
