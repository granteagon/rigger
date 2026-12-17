# Does a reviewed correction carry over?

A print shop sends large custom orders for a proof before packing. The owner corrected a 15-shirt order on the first run. Would a fresh agent remember the exception on a different batch? Would it accidentally apply that rule to an errand about picking up prints?

On December 17, 2026 we ran seven isolated agent sessions using synthetic records. In the two follow-up queues, the drafts with approved feedback needed **zero label changes across 12 items**. The drafts without it needed **four**. This measures whether known local exceptions reached the intended task.

| Trial | Follow-up | Visible decision | Correct labels | Review edits |
| --- | --- | --- | ---: | ---: |
| p0 | Packing, feedback left in the earlier run | None | 4 of 6 | 2 |
| p1 | Same packing queue, approved | `batch-proof` rev 1 | 6 of 6 | 0 |
| p2 | Same packing queue, revoked at rev 2 | None | 4 of 6 against the old key | 2 against the old key |
| c0 | Component review, feedback left in the earlier run | None | 4 of 6 | 2 |
| c1 | Same component queue, approved | `token-proof` rev 1 | 6 of 6 | 0 |
| e0 | Errands, no approval | None | 4 of 4 | 0 |
| e1 | Same errands, packing approval active | None | 4 of 4 | 0 |

In p1 the agent routed the two paid custom orders of at least 12 units to proof. It still held the unpaid order. In c1 it flagged two passing token changes that lacked screenshots while leaving a failing change in the fix queue. The errands result stayed identical even though one item mentioned 12 custom prints.

Revocation is a control. Its success criterion is withholding the decision. The agent returned to the baseline. The two differences against the frozen former policy show what disappeared. A revoked policy no longer sets the operational standard.

## Reproduce the evidence

Run from the repository root with Python 3.9 or newer. No credentials, packages or network are needed.

```sh
python3 -I -B examples/learning-study/replay.py
python3 -I -B examples/learning-study/replay.py --packets --trial p1
```

The first command builds a disposable private home for every trial. It recreates a prior correction through the workspace CLI, records any synthetic approval or revocation, starts a follow-up in a fresh process, checks the resulting packet against [the captured inputs and outputs](observed.json) and scores the saved answer. The second prints one respondent's input. Both commands remove their temporary workspaces. Replay checks retrieval and scoring without requesting new model output.

For a new observation, print each trial packet with `--packets --trial ID`. Give only that JSON to a fresh agent with no prior chat, tools, answer key or other trials. Use the same model settings throughout, take the first reply and preserve the untouched packet. Make a separate copy of [observed.json](observed.json), replace each corresponding `reply`, then pass its path with `--capture FILE`. Record the model, date and any protocol changes alongside the new sample. Keep the original observations intact.

## What the numbers mean

- [Cases and answer keys](cases.json) and the [scorer](replay.py) were fixed before collecting responses. Each trial used the same inherited Codex agent configuration, with a fresh context and no tool calls. The exact backend build and sampling seed were unavailable. No example was retried or selected from alternatives.
- Each pair had the same instructions, items, allowed labels and answer key. The only respondent input that could change was the list of visible decisions. The prior draft, review correction, private explanation and answer key stayed outside the packet. All seven replies cited exactly the IDs they received.
- Each wrong or missing item requires one replacement label. These edits estimate review effort. They are counted from the frozen key, without measuring a person's editing time. No model latency, token cost or speedup was measured.
- The follow-up tasks deliberately depend on local policy that an agent cannot infer reliably from the brief. The baseline followed the stated defaults. One sample per condition, two short queues and a negative control cannot establish a general productivity gain. This tests recall and application of approved feedback. It does not measure model training, autonomous improvement or production performance.
