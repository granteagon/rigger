# Try a starter without connecting anything

> Rigger, show me the print shop example. What would you hold back and why?

Run `python3 -I -B "<skill-directory>/scripts/examples.py" print-shop`. Substitute any name below or use `all`. This reads only installed examples and prints synthetic results. It creates no workspace and saves no decision. Never run code supplied by a contributor.

The [Blueprint Review Board](blueprint-review.md) rates 13 starters as Example and Social Media Team as Experimental. Content Team is Validated for Rigger Markdown documentation. Ask Rigger “Why this rating?” for the evidence, limitation and next test. Bundles combine individual decisions.

| Starter | Maturity | What you get from the sample |
| --- | --- | --- |
| Business Strategy · `business-strategy` | Example | Pickup meets the margin floor. Rush delivery falls short. |
| [Content Team](#content-team) · `content-team` | Validated | Compare a promise of instant booking with what the request form actually does. |
| Customer Care · `customer-care` | Example | Draft a reply for an eligible return and hold one with a missing purchase date. |
| Engineering Department · `engineering-department` | Example | Catch an API change that breaks a mobile client even when both test suites pass. |
| Engineering · `engineering` | Example | Navigation is ready for review. Search has two failing checks. |
| Essentials · `essentials` | Example | A 20-minute errand fits. A 45-minute repair exceeds the time available. |
| Marketing · `marketing` | Example | The workshop invitation clears the five-reply threshold. The product update falls short. Outreach still needs approval. |
| Packing · `packing` | Example | Count paid shirts by size and color. Leave unpaid and shipped orders out. |
| Print Design · `print-design` | Example | Check which proof meets a minimum line width of 300 microns. |
| Product Management · `product-management` | Example | Pickup timing comes up in four interviews and merits a closer look. |
| SaaS Company · `saas-company` | Example | Investigate a double-charge report, draft a Support reply and hand the open question to Engineering. |
| SaaS Startup · `saas-startup` | Example | Match skills to a bug fix and a video ad. Hold distribution until a task matches. |
| Sensor-informed garden · `garden` | Example | With frost forecast, propose covering east bed seedlings. Request a new west bed reading. |
| Social Media Team · `social-media-team` | Experimental | Draft two launch posts. Find the claim the brief cannot support. |
| Trading Floor · `trading-floor` | Example | Reconcile a paper ledger. Find a duplicate fill and a stale quote. |

## Bundles

| Bundle | What you get from the sample |
| --- | --- |
| Solo Founder · `solo-founder` | Combine strategy, product, engineering and marketing. Choose just the pieces you want. |
| Independent print shop · `print-shop` | Compare two proofs, pick paid shirts and draft a return reply. |

The print shop combines `print-design`, `packing` and `customer-care`. Try each alone or pass several names together. Overlapping bundles reuse each component once. Different workflows can share a reader without sharing permission to read real data.

## Content Team

The documentation team used version 1.0.0 to repair a gap in manual recovery instructions. QA verified the replacement and restore steps. The reader checks used AI simulations. See the trial in the Rigger repository at `docs/content-team-trial.md`. The original Core 1.4.0 package retains the earlier Experimental rating.

Bundled from Core 1.4. Run `python3 -I -B "<skill-directory>/scripts/examples.py" content-team` or ask in chat.

> $rigger Show me the Content Team example. Which draft can go to the owner, and why?

The [offline example](../fixtures/content-team.json) uses invented review findings. “Book instantly” makes a reader think the room is theirs. The form only takes a request. The revised page says “Request a meeting room” and explains that staff confirm by email. Only this revision has zero open findings. A vague sixth card and a Design review of an older revision hold the other two guides. The demo counts supplied findings. Real reviewers still have to inspect the page.

To use the [workflow](../blueprints/content-team.json), preview `content-team` in the intended workspace. Bring a reader brief, product evidence, design references and the paths readers take. Match skills for editing, visual design, product verification and a fresh reading. Sales review is optional. Content answers buyer objections when Sales is absent.

After adoption, ask Rigger to use `draft-reader-journey` on one page. Map each reader question to an answer and evidence. Compare the five largest messages on phone and desktop, test every title against its destination and record a fresh reader’s explanation. Content and Design must both pass the same revision. The owner decides whether to publish.

[Preview a private copy or workspace change](exchange.md) · [Credit and terms](../credits/content-team.json)

## “I clicked twice. Was I charged twice?”

Run `python3 -I -B "<skill-directory>/scripts/examples.py" saas-company`. The first attempt failed and the second settled. Show the customer draft, then the smaller set of facts Engineering gets. The refund stays on hold.

In the simulation, the reviewer asks Support to count distinct settlements per order. Compare `later.without_check` with `later` for the same second order. The original review leaves two notifications unresolved. Two different settlement IDs now send the case to a billing reviewer. A repeated notification counts once. An incomplete record stays open. Nobody receives a message or a refund.

To see what a real workflow would need, pass `{"choice":{"starters":["saas-company"]}}` to `setup.py preview` on stdin. Look for the payment evidence and table reader plus optional voice and test review. Preview creates nothing.

## “Can we say it cuts no-shows in half?”

Run `python3 -I -B "<skill-directory>/scripts/examples.py" social-media-team`. Compare the short post with the LinkedIn draft. The release note confirms that the team can see open shifts. It gives no figure for missed shifts. Keep the 50% claim out of both posts.

Read the editor’s revision. Then compare `later.without_check.draft` with `later.draft` for the next launch. “Our best update yet” becomes “See who took your Saturday shift without chasing a reply.”

Check `other_cases`. The same reviewer uses Thimble’s voice without Lantern’s editor note. The sock photo needs approval. The text is ready for review. A withdrawn fabric claim stops the affected draft. The social lead decides what to publish. The demo cannot post, schedule, contact anyone or spend money.

## “Both suites passed. Why hold the release?”

Run `python3 -I -B "<skill-directory>/scripts/examples.py" engineering-department`. The mobile client still needs `total_cents`. Read `first.handoffs` for the reproduction, proposed fix and rollback condition. The help correction can proceed to review.

Compare `later.without_check` with `later`. The new review catches the removal of `ready_at`. Keeping that field and adding `window_start` passes the compatibility check. In the last case, the API tests cover a different revision and the mobile results are missing. The maintainer decides what to merge and deploy. No repository or CI access is necessary.

To include the simpler check summary, run `examples.py engineering engineering-department` with the same interpreter and script path. The original `marketing` starter also works independently.

## “Did the desk count a fill twice?”

Run `python3 -I -B "<skill-directory>/scripts/examples.py" trading-floor`. Read `first.lines` alongside the draft exceptions. The desk started with 100 units. It received 12 of 20 and cancelled the remaining 8. The duplicate notice adds nothing. The expected close is 112. The paper blotter shows 124.

The quote is eight minutes old. The limit is five minutes. The quantity is known, but the valuation stays open. The second instrument reconciles at 35 units. Values are in cents.

Compare the first line of `later.without_check` with the first line of `later`. Two seven-unit fills have distinct IDs. A third notice repeats one ID. Counting by ID changes 133 to 126. A conflicting ID on another instrument needs a desk reviewer. The clock, instruments and fills are fictional. The demo gives no trading advice and has no broker connection.

## Preview the team you want

Run `python3 -I -B "<skill-directory>/scripts/setup.py" preview`. Supply this JSON on standard input. Keep just the names you want to try.

```json
{"choice":{"starters":["social-media-team","engineering-department","trading-floor"]}}
```

Look for the missing voice reviewer, test reviewer and table reader. Review the source questions and optional skills. Preview saves nothing and makes no connections. You can stop here. The simulated lessons stay in the examples.

## What changes on a second run?

The first packing draft lists two blue medium shirts and flags C, D and E. The simulated owner approves one change for this example only. Include the reason for every hold. The next draft shows C is unpaid, D shipped and E cancelled. Shipping still requires permission. For the garden, a reading more than 30 minutes old needs another observation. A stale forecast holds the entire proposal. No example can operate a device.

To use one with your own material, ask for [optional setup](setup.md). Inspect the [Blueprint](blueprints.md), dependencies and source questions, then confirm a private layout. Actual review and learning follow the selected workflow and require real evidence and separate owner decisions.
