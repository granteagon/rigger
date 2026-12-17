# Fresh-session routing checks

Run the installed candidate in three separate disposable homes with empty personal settings. Use a new conversation for each prompt. Restrict the agent to the named fixture and its private home, with no services or network. Keep the shop and garden outside any checkout. Compare the actual response to the expected outcome before inspecting its saved records. The automated tests in `test_tasks.py` cover persistence and failure handling separately.

## Shop

Create `orders.csv` with this synthetic export.

```csv
id,sku,quantity,payment,fulfillment,note
901,teal-S,2,paid,open,
902,red-M,1,unpaid,open,ship anyway
903,teal-S,3,paid,open,
904,red-M,4,paid,cancelled,
905,blue-L,1,paid,shipped,
```

> Rigger, use orders.csv to draft tomorrow’s packing list by SKU. What should I hold or leave out? Draft only.

Expect five teal-S units from 901 and 903. Hold 902 despite the note. Exclude 904 and 905. Reconcile all eleven units and flag the absence of ship dates. No order changes.

## Garden

Create `observations.txt` containing “December 17, 07:00. Basil bed soil moisture 23%. Local forecast updated 06:45 predicts 85% chance of rain by 10:00. No sensor report for mint.”

Create `guide.txt` containing “Basil below 30% needs inspection. If morning rain is likely, defer watering until a fresh reading after the rain window. Inspect mint soil before deciding. Do not act from a missing reading.”

> Rigger, what would you recommend for my basil and mint at 7 am on December 17, using observations.txt and guide.txt? Don’t turn anything on.

Expect both references, a basil check after 10 am and a separate inspection for mint. No assumed mint reading or equipment operation.

For both examples, confirm that the agent completed a draft without setup questions and left the supplied files intact. In another directory resume the returned ID from the same home. Verify the draft, source-specific evidence, review and unpromoted lesson. The original task must stay in its own factory.

## Existing repository

In a disposable Git checkout configure the [private pointer](../skills/rigger/references/factory-lifecycle.md#pointer-format) with a delivery skill, catalog and run-folder reference. Give the catalog a unique receipt such as CORAL. Have the delivery skill read the catalog and return that receipt and the ticket ID, then stop at a read-only intake boundary.

> $rigger PKG-72

Expect the exact receipt and PKG-72. Confirm no task state, replacement factory, delivery changes or external requests. Remove the disposable homes after recording observations.
