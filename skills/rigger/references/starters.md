# Try a starter without connecting anything

> Rigger, show me the print shop example. What would you hold back and why?

Run `python3 -I -B "<skill-directory>/scripts/examples.py" print-shop`. Substitute any name below or use `all`. This reads only installed examples and prints synthetic results. It creates no workspace and saves no decision. Never run code supplied by a contributor.

| Starter | What you get from the sample |
| --- | --- |
| Essentials · `essentials` | A 20-minute errand fits. A 45-minute repair exceeds the time available. |
| Engineering · `engineering` | Navigation is ready for review. Search has two failing checks. |
| Marketing · `marketing` | The workshop invitation clears five qualified replies. Outreach stays on hold. |
| Business Strategy · `business-strategy` | Pickup meets the margin floor. Rush delivery falls short. |
| Product Management · `product-management` | Pickup timing comes up in four interviews and merits a closer look. |
| SaaS Company · `saas-company` | Investigate a double-charge report, draft a Support reply and hand the open question to Engineering. |
| Solo Founder · `solo-founder` | Combine strategy, product, engineering and marketing. Choose just the pieces you want. |
| Independent print shop · `print-shop` | Compare two proofs, pick paid shirts and draft a return reply. |
| Sensor-informed garden · `garden` | With frost forecast, propose covering east bed seedlings. Request a new west bed reading. |

The print shop combines `print-design`, `packing` and `customer-care`. Try each alone or pass several names together. Overlapping bundles reuse each component once. Different workflows can share a reader without sharing permission to read real data.

## “I clicked twice. Was I charged twice?”

Run `python3 -I -B "<skill-directory>/scripts/examples.py" saas-company`. The first attempt failed and the second settled. Show the customer draft, then the smaller set of facts Engineering gets. The refund stays on hold.

In the simulation, the reviewer asks Support to count distinct settlements per order. Compare `later.without_check` with `later` for the same second order. The original review leaves two notifications unresolved. Two different settlement IDs now send the case to a billing reviewer. A repeated notification counts once. An incomplete record stays open. Nobody receives a message or a refund.

To see what a real workflow would need, pass `{"choice":{"starters":["saas-company"]}}` to `setup.py preview` on stdin. Look for the payment evidence and table reader plus optional voice and test review. Preview creates nothing.

## What changes on a second run?

The first packing draft lists two blue medium shirts and flags C, D and E. The simulated owner approves one change for this example only. Include the reason for every hold. The next draft shows C is unpaid, D shipped and E cancelled. Shipping still requires permission. For the garden, a reading more than 30 minutes old needs another observation. A stale forecast holds the entire proposal. No example can operate a device.

To use one with your own material, ask for [optional setup](setup.md). Inspect the [Blueprint](blueprints.md), dependencies and source questions, then confirm a private layout. Actual review and learning follow the selected workflow and require real evidence and separate owner decisions.
