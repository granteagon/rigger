# Run-folder contract

Adapt these example paths and fields to existing project conventions. Put the resulting contract alongside the generated factory skill. Resolve the example data paths below under the factory’s private state directory by default, including in team mode. Preserve the recorded location of existing runs.

For project decisions, record the source authority, decision ID, revision and permitted scope at intake. In the plan, connect each affected deliverable to its required check and exception. In review, give the observed result, reviewed artifact revision and evidence location for each check. Record an inaccessible or disputed requirement as a gap. Resume against the current authorized view and preserve the earlier evidence. Keep workspace-owned values out of reusable repository records.

Create a distinct `data/runs/<ticket>/r<n>/` during intake. Allocate a fresh run directory without overwriting another run. Resume an explicitly selected run in place. The orchestrator owns the following records:

| Record | Write point |
| --- | --- |
| `intake.md`, `spec-diff.md`, `plan.md` | At the end of the corresponding phase, before advancing. Link criteria to source evidence. |
| `review/round-<n>/findings.md` and `decisions.md` | At the close of each review round. Preserve earlier rounds and identify the reviewed revision. |
| `ledger.jsonl` | Append a phase-completion event after its artifact is saved. On resume, reconcile the artifact and event before starting another phase. |
| `faults.jsonl` | Append at discovery. Use a stable ID and source identifier. Append a linked update if attribution becomes clear later. Deduplicate repeated provider events. |
| `questions/round-<n>.md` | When a material decision blocks the next action. Persist question IDs, evidence, affected criteria, checkpoint, replies and current disposition. Pair the file with wait/resume events in the ledger. |
| `retro.md` | At closeout, account for all fault IDs and record the reasoning behind proposed process edits. |
| `data/triage/<date>.md` | Outside the run folder, add a dated disposition for each fault, keyed by run and fault ID. |

Example records from a fictional run, one JSON object per line in the corresponding file. Use the phase identifiers defined by the generated factory throughout. In a numbered factory, the phase table might map 10 to PR feedback and 11 to retrospective. This example uses stage names.

```json
{"event":"phase_complete","run":"DEMO-42/r1","phase":"plan","artifact":"plan.md"}
```

```json
{"event":"fault_found","id":"DEMO-42-r1-f1","source":"PR-9/comment-17","revision":"1a2b3c4","found_phase":"pr-feedback","summary":"Duplicate delivery sends a second notification"}
{"event":"fault_attributed","id":"DEMO-42-r1-f1","expected_phase":"plan","evidence":["plan.md","review/round-2/decisions.md"],"reason":"The intake linked the retry contract, but the plan omitted the duplicate-delivery criterion"}
```

After approval, the webhook skill might gain this instruction: “When a provider retries deliveries, include a same-event-twice acceptance test. [DEMO-42-r1-f1]” Use a qualified ID where ticket-only IDs would collide across runs. A proposal awaiting approval lives in triage.
