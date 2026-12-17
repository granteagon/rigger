# Eleven ways a workflow can learn

Try a prompt with the facts supplied here. Each walkthrough shows one way to organize the work, the sources a reviewer would check and a sample result. You can start with one assistant. The prompts work without connecting any accounts.

**Replay** links to a recorded trial or an offline sample. The walkthroughs adapt those examples for reading. **Concept** shows a possible setup with fictional data. No example grants permission to publish, spend money or operate equipment.

## 3D printing

![A printer nozzle building a bracket beside a small test piece](printer.svg)

**Concept** · [See how to keep lessons with the right workflow](../../skills/rigger/references/shared-knowledge.md)

### Check the fit before you spend six hours printing

The bracket looks perfect. The lid won’t slide in. You’ve already printed a little test piece that would have told you why.

> $rigger My last six-hour print used a 2.0 mm slot. The lid jammed. I tested the same lid on three short samples with the same printer, filament and settings. It jammed at 2.0 mm, slid smoothly at 2.2 mm and rattled at 2.4 mm. The new bracket still says 2.0 mm. Review it and suggest a check for future prints. Leave the file and printer alone.

#### Inside Rigger

- **Workshop → Fit tests** Match the printer, material and settings to the sample notes. Find the slot that let this lid slide without rattling.
- **Design → Model review** Compare that result with the dimension in the new drawing. Pass the discrepancy to the person who owns the model.

#### Sample print review

- **Hold the long print** The drawing still calls for the 2.0 mm slot that jammed.
- **Try 2.2 mm** That sample slid smoothly. Confirm the revised drawing before starting the printer.

Next time, give the reviewer the fit notes with the drawing. If you switch filament, have it ask for a fresh test piece before it recommends a dimension.

## Garden care

![A seedling under a frost alert beside a thermometer](garden.svg)

**Replay** · [Run the offline garden starter](../../skills/rigger/references/starters.md)

### Protect seedlings with timely frost checks

The west bed has the coldest reading in the garden. It’s also the only sensor that hasn’t reported in three hours.

> $rigger Frost is forecast. Cover seedlings at or below 4 °C. Ignore readings older than 30 minutes. East bed 3 °C ten minutes ago, west bed 1 °C three hours ago, greenhouse 8 °C fifteen minutes ago. Where should I go first? Explain every hold. Advice only.

#### Inside Rigger

- **Garden care → Sensor checks** Compare each timestamp with the 30-minute limit. Pass the two current readings along and flag the west sensor for a manual check.
- **Garden care → Frost watch** Apply the cover rule to the fresh readings. Keep the reason for each hold on the gardener’s list.

#### Sample frost report

- **East bed · Cover now** The current reading is 3 °C. Take a cover with you.
- **West bed · Check now** The last reading was 1 °C three hours ago. Take a thermometer and a spare cover. If it’s still at or below 4 °C, cover the seedlings.
- **Greenhouse · No cover needed** The reading was 8 °C fifteen minutes ago.

The first report put the west bed and greenhouse on hold together. Asking for a reason beside each hold changes what you take with you on the way out the door.

## Physics lab

![A pendulum swinging beside a stopwatch and a lab notebook](lab.svg)

**Concept** · [See how workflows check their sources](../../skills/rigger/references/source-bindings.md)

### Catch a counting error before it becomes a discovery

One pendulum appears to swing twice as slowly as the others. Then you notice a pencil mark in the margin of the lab notebook.

> $rigger Review our pendulum results. We timed 10 full swings in 16 seconds for A, 20 in 32 seconds for B and an unknown count in 16 seconds for C. The spreadsheet divides every time by 10. Compare seconds per swing, flag missing evidence and suggest a check for the next lab. Keep the raw notes intact.

#### Inside Rigger

- **Physics → Lab notebook** Match each trial to its own swing count. The note beside B says 20. Leave C’s missing count blank.
- **Analysis → Results review** Divide elapsed time by the recorded count for each trial. Check the spreadsheet formula against the notebook before explaining the difference.

#### Sample lab notes

- **A and B agree** Both took 1.6 seconds per swing. The spreadsheet reports 3.2 for B because it divides by 10.
- **Leave C out for now** Look for the count in the original record. The elapsed time alone can’t tell you how many swings someone counted.

Next time, have the recording and analysis skills share one rule. A trial needs both a time and a count before it can go on the graph.

## Home network

![A Wi-Fi router connected to a television and laptop](network.svg)

**Concept** · [Explore checks for missing evidence](../../skills/rigger/references/ordinary-tasks.md)

### Find the pattern behind movie night dropouts

The picture freezes halfway through the movie. By the time you find the router password, everything works again.

> $rigger Compare my notes. Friday at 8:12 the TV and a Wi-Fi laptop lost their streams. A wired laptop kept streaming. Saturday at 9:03 the TV froze and nobody checked anything else. Draft a short checklist for the next freeze. Don’t change any network settings.

#### Inside Rigger

- **Home network → Incident log** Group observations by time and connection type. Keep the two nights separate.
- **Home network → Troubleshooting** Compare the affected devices with one that kept working. Flag incomplete comparisons before drawing conclusions.

#### Sample troubleshooting note

- **Friday** Both Wi-Fi streams stopped while the wired stream continued. Start with the wireless connection. The evidence doesn’t identify the cause.
- **Saturday** Only the TV has a recorded result. We can’t tell whether Friday’s problem came back.

Next time, have the logging skill prompt you for one wired and one wireless result while the picture is still frozen. The reviewer gets a comparison it can actually use.

## Whole-house monitoring

![A house with a water sensor and a missing status signal](house.svg)

**Concept** · [See how to check the age of a reading](../../skills/rigger/references/source-bindings.md)

### Catch a silent leak sensor before you leave town

The house dashboard says “No leaks.” The sensor under the washing machine hasn’t checked in since Tuesday.

> $rigger It’s Friday at noon. My leak sensors should report every hour. The kitchen reported dry at 11:45 today, the basement reported dry at 11:30 today and the laundry room last reported dry on Tuesday. Draft my pre-trip checklist. Flag reports older than an hour. Don’t operate any devices.

#### Inside Rigger

- **Home care → Sensor review** Compare each timestamp with the reporting interval before reading the wet or dry value.
- **Home care → Departure checklist** Put rooms with missing or stale readings on the walkthrough list. Keep device health separate from evidence of a leak.

#### Sample departure checklist

- **Check the laundry room** Tuesday’s reading can’t tell you whether the floor is dry today. Inspect the area and check why the sensor stopped reporting.
- **Kitchen and basement** Both reported dry within the last hour. Keep the timestamps beside the readings.

Next time, ask the dashboard and departure checklist to share the same freshness rule. A silent sensor should show up as “unknown” in both places.

## Print shop

![A folded shirt and a proof sheet stamped for review](shop.svg)

**Replay** · [Compare packing trials p0 and p1](../learning-study/README.md)

### Fulfill orders more reliably with learning loops

At eleven shirts, a paid custom order can go straight to packing. At twelve, the printer needs to see a proof. Your packing list missed the cutoff.

> $rigger Make a packing list. I have paid custom orders for 11, 12 and 18 shirts, a paid order for 12 plain shirts and an unpaid custom order for 20. Hold unpaid orders. Paid custom orders of 12 or more need a proof first. Group the orders by what I should do next. Don’t release anything.

#### Inside Rigger

- **Operations → Order desk** The payment check puts the unpaid order aside before anyone looks at quantities.
- **Production → Print review** The printer’s proof rule applies to custom work. The reviewer checks the order right at the cutoff and lists the orders that can go straight to packing.

#### Sample packing list

- **Pack now** 11 custom shirts and 12 plain shirts.
- **Get a proof first** 12 custom shirts and 18 custom shirts. Wait for the printer’s approval.
- **Hold for payment** 20 custom shirts. Check the proof requirement again once payment clears.

The owner first caught this on an order for 15 shirts. In the recorded six-order trial, sharing that correction caught both the 12 and the 18 without holding up the plain shirts.

## Brand launch

![A new wordmark sketched beside two color swatches](brand.svg)

**Concept** · [Try the shared naming decision](../../skills/rigger/references/shared-knowledge.md#brand-change-example)

### Keep your brand consistent across channels

The new sign says Willow Arc. The homepage and social profile still use the name you approved last week. One old mention belongs there.

> $rigger We renamed Juniper Lane to Willow Arc for web and social. Our homepage says “Welcome to Juniper Lane.” Our profile says “Juniper Lane · Handmade lighting.” The history page says “We opened as Juniper Lane in 2019.” Mark up the changes. Keep the history accurate. Don’t publish.

#### Inside Rigger

- **Brand → Naming** Check the approved name and its audience. In a workspace, the owner can also see which saved web and social drafts relied on the old decision.
- **Marketing → Web and social** Compare the supplied lines with the naming decision. The editor distinguishes a current name from a historical reference.

#### Sample copy review

- **Homepage · Replace** “Welcome to Willow Arc.”
- **Profile · Replace** “Willow Arc · Handmade lighting.”
- **History · Keep** “We opened as Juniper Lane in 2019.”

A global replacement would have rewritten the company’s history. Give the next review the same exception. Ask the designer for the profile image separately before signing off on the whole account.

## Search visibility

![A magnifier checking a short answer against a source page](search.svg)

**Concept** · [Explore how to check a source](../../skills/rigger/references/ordinary-tasks.md)

### Give customers clear answers before they order

Tuesday is the earliest pickup in a normal week. A customer reading “Fast pickup” at checkout has no way to work that out.

> $rigger Our shop prepares orders in two business days, starting the next business day for orders in by noon. We’re open Monday through Friday except holidays. Someone ordering Friday at 10 am asks about Monday pickup. Write a short answer for checkout. Show the calculation and test a Monday holiday. Draft only.

#### Inside Rigger

- **Operations → Pickup desk** Use the order time and shop policy to count open days. Flag the holiday calendar as missing for any specific date.
- **Marketing → Search content** Give the writer the customer’s exact question and the count. Put the answer beside the order button and check the holiday case before publishing.

#### Sample checkout copy

- **Can I pick it up Monday?** “Order by noon Friday for Tuesday pickup. If Monday is a holiday, the earliest pickup is Wednesday.”
- **Reviewer’s note** In a normal week, Monday is day one and Tuesday is day two. With Monday closed, count Tuesday and Wednesday instead.

Ask the shop to confirm any other closures before posting a date. Keep the calendar check for the next pickup page.

## Social campaign

![One campaign notice adapted for a phone and a newsletter](social.svg)

**Concept** · [See how to pass work between teams](../../skills/rigger/references/workspaces.md)

### Keep every campaign in sync with bookings

You had six seats left when you wrote the invitation on Tuesday. It’s Friday, and the workshop starts tomorrow.

> $rigger Draft an Instagram caption, a LinkedIn post and a short email to returning students for Saturday’s block printing workshop. Everyone will carve a stamp and print a tote. Booking is linked in our profile and at /workshops. Tuesday’s count was six seats. I don’t have today’s count. Don’t schedule anything.

#### Inside Rigger

- **Events → Booking desk** Check the date on the attendance report. Pass on the workshop details and flag the seat count as stale for every channel.
- **Marketing → Social and email** Use the same offer in three drafts. The editor checks each call to action against the booking links and holds any claim about availability.

#### Sample campaign drafts

- **Instagram** “That pattern on the tote? You’ll carve the stamp yourself. Join us Saturday for block printing. Booking link in our profile.”
- **LinkedIn** “See how a single hand-carved stamp becomes a repeating pattern. Spend Saturday printing your own tote in our block printing workshop. Details at /workshops.”
- **Email** “Ready to print on fabric? Come back Saturday to carve a stamp and try it on a tote. Check availability at /workshops.”

Have the organizer check bookings before scheduling. If the workshop has sold out, all three invitations need another look.

## Design systems

![A spacing measurement between two states of a button](components.svg)

**Replay** · [Inspect the component reviews c0 and c1](../learning-study/README.md)

### Catch visual regressions before you merge

A green build tells you the checks passed. To see what happened to the button, the designer still needs a screenshot.

> $rigger Sort these changes for review. A fixes a docs typo. B renames a spacing token. C and E update color tokens. D adds a color token. F updates a test fixture. Only C failed checks. Only D has a screenshot. Failures need fixes first. Passing token changes without screenshots need visual review. List what can proceed and what needs evidence. Don’t merge.

#### Inside Rigger

- **Engineering → Component checks** Match each change with its test result. Send C to the fix queue before applying any visual review rules.
- **Design → Visual review** Compare the passing changes with the screenshot list. The designer’s rule covers spacing and color tokens, so B and E both need images.

#### Sample review queue

- **Request screenshots · B and E** Capture the button before and after the change in the same state and at the same width.
- **Fix first · C** Resolve the failed check and rerun it. Revisit the missing screenshot once it passes.
- **Ready for maintainer review · A, D and F** D includes the requested evidence. A and F leave the design tokens alone.

The recorded trial initially cleared B and E. Sharing the designer’s correction caught both on the next pass. The trial measured routing. Someone still has to compare the screenshots to tell whether the button moved.

## Repository maintenance

![Two separate repository branches with independent check marks](maintenance.svg)

**Concept** · [Inspect the two-repository test](../../tests/test_workspace.py)

### Verify dependency updates across repositories

Both lockfiles changed. The web app passed its tests. The worker timed out. Which maintainer can you ask for a review?

> $rigger Prepare a review note for a dependency update from 2.3 to 2.4. The web lockfile changed at revision A and its tests passed there. The worker lockfile changed at revision B and its test run timed out. Tell me what’s verified in each repo and what to rerun. Don’t run commands, open a PR or merge.

#### Inside Rigger

- **Engineering → Web maintenance** Pair the web lockfile change with the passing test report for revision A. Hand that evidence to the web maintainer.
- **Engineering → Worker maintenance** Check revision B against its own test log. The same review skill applies, but the web result can’t clear the worker.

#### Sample maintainer notes

- **Web · A · Ready for review** Dependency 2.3 → 2.4. Tests passed at A. No rerun needed for that revision.
- **Worker · B · Verification pending** Dependency 2.3 → 2.4. The run timed out. Rerun the worker suite at B and attach the result before requesting review.

Keep the revision beside every test result. If the worker changes again, the next reviewer can tell immediately which evidence needs refreshing.
