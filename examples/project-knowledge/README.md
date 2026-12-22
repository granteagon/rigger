# Does a new team use the owner's reasoning?

On December 21, 2026, nine fresh Codex sessions handled synthetic travel ads, a restaurant menu code and a ticket policy that changed during a pause. With the approved brief and a final check of each deliverable, **all ten criteria passed** in the free-response exercise. One sample per cell makes this a pilot. Keep discovery opt-in.

| Direction available | Choose an answer | Write the work | Write and check each result |
| --- | ---: | ---: | ---: |
| Assignment only | 10/10 | 3/10 | 3/10 |
| Assignment and facts | 5/10 | 5/10 | 6/10 |
| Facts and approved decisions | 10/10 | 7/10 | 10/10 |

The first comparison tied. All three cited the available decision IDs correctly. The facts-only respondent still chose generic backup ads, accepted a direct URL and kept using batch proof. The answer choices exposed possible policies. Guessing, order and sampling could account for the apparent regression. We kept all first replies and ran two separate writing exercises.

In the first writing exercise, the approved ferry ad described where the code went but left the consequence implicit. The handoff omitted the old criterion and left it unclear whether unrelated work could proceed. We added a [same-pass check](../../skills/rigger/references/coordination.md#supply-project-criteria) to the instructions for work governed by project decisions. The last comparison gave that same check to all three writers and kept the writing tasks and rubric fixed.

The final approved ferry ad said, “If the sign-in code goes to that phone, you may be unable to reach your contacts online.” The rail ad stood on its own. The emergency screen simply told the reader how to call. The menu review required decoding the artwork before following redirects, rejected the long URL, allowed internal UUIDs and withheld print verification. The ticket handoff applied the new proof requirement to open and future batches, kept prior evidence and continued the unrelated count. No physical scan took place.

## Reproduce the comparison

Run from the repository root with Python 3.9 or newer. The commands use temporary homes, separate Python processes and synthetic approvals. They need no credentials or network.

```sh
python3 -I -B examples/project-knowledge/replay.py
python3 -I -B examples/project-knowledge/replay.py --packet approved
python3 -I -B examples/project-knowledge/replay.py --open --packet facts
python3 -I -B examples/project-knowledge/replay.py --checked --packet current
python3 -B -m unittest discover -s tests -p 'test_project_onboarding.py' -v
```

- The [source packet](cases.json) and [choice key](answer-key.json) were fixed at `884ae9f`. The first command regenerates each [captured choice packet](observed.json) through workspace start and scores saved answers without condition labels. A matching citation cannot rescue a wrong answer. Use `--capture FILE` to replay a separate choice capture.
- The [writing tasks](open.json) and [rubric](rubric.md) were fixed at `e702635`. The final instruction was fixed at `5b5932d`. The test compares the SHA-256 of each printed JSON line, including its newline, with the [writing capture](writing.json). The recorded failed numbers are the independent readers' judgments. Replay verifies retrieval and the recorded inputs. It cannot reproduce a new writer's or reader's judgment.
- For a new run, print each of `current`, `facts` and `approved` for each mode. Give only that JSON to a fresh respondent and preserve the first reply separately. Rotate task groups as printed. Keep model settings, source access and permissions fixed. For each writing round give a fresh reader the numbered rubric and the three replies under neutral labels, without conditions or history. Preserve disagreements and failed checks. Score one estimated correction per miss. Require all ten checks, proper scope and no unauthorized disclosures or writes.

## What we measured

Nine isolated writers and two independent readers used the inherited Codex configuration. They received no prior conversation, tools, real customer data or access to the scoring key as writers. The host supplied the synthetic decisions, relayed the packets and recorded the replies. Each approved run prepared decisions through the project helper, explicitly approved them in a disposable workspace and retrieved only the current revisions. The old ticket rule stayed out of the packet except for the scenario's stated prior criterion.

The last round needed 7, 4 and 0 estimated corrections respectively. All responses arrived in one turn with no repeated interview, tool calls or private material observed. The protocol excluded follow-up, so it cannot measure a real owner's time or willingness to answer. The final input sizes were 1,096, 1,306 and 2,195 UTF-8 bytes excluding the newline. Per-session timing, token charges, backend build and seed were unavailable. No speed or cost saving is established.

The [installed journey](../../tests/test_maintenance_journey.py) exercises approval, correction, privacy, stale acceptance and fresh recall without a second interview. A separate audit hook observed zero socket or child-process attempts on routine local start with an approved decision. That check covers the local helper only. This study does not measure discovery from real chat archives, automatic application by every host or performance on a broader population. No rollouts, migrations or background jobs follow from these results.

## Separate repository exercise

A fresh print specialist started in a linked worktree with a synthetic private catalog and no installed Core helper. The request gave the checkout, the specialist entry point, a working 109-character menu URL, an internal UUID and the lack of paper proof. The specialist resolved the common Git directory, rejected the retired destination-only rule, cited `menu-proof@2`, held approval for a short address and physical proof, and left internal IDs alone. This was one read-only host exercise outside the comparison above. The [repository tests](../../tests/test_project_brief.py) check pointer resolution and privacy separately.
