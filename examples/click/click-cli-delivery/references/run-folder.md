# Click run records

Use `$CLICK_FACTORY_DATA` if the caller specifies an evidence root. Otherwise use `data/` relative to the checkout. An external root keeps local run records out of a contributor patch. Put runs at `<root>/runs/<ticket>/r<N>/` and triage at `<root>/triage/YYYY-MM-DD.md`. Use a path-safe ticket slug and keep the original identifier in intake. Allocate a new run with exclusive directory creation and advance to the next number on collision. Resume only an explicitly selected run. The orchestrator serializes writes to the run and to shared triage or memory.

## Write points

At allocation, create the run directory, `ledger.jsonl` and `faults.jsonl`. Record `run_opened` before dispatching work. Each phase owns the artifact named in the skill's phase table. Write the artifact through a temporary file in the same directory, rename into place, verify its content against the gate and then append `phase_complete` to the ledger. Keep commands, scope, UTC timestamps and revision identifiers with the evidence. Logs can be attached as relative paths. Retain previous implementation, delivery or monitor evidence when re-entering a phase, for example as `delivery-v2.md`. Link the new file in the ledger. Store subsequent reviews as `review/round-2/`, `round-3/`, etc. Each round holds `findings.md` (including a clean result) and `decisions.md` (accept, decline, defer with owner, or clean). Record reviewer, revision, criterion, source and rationale.

Example JSONL events (illustrative identifiers). Use one object per line. Each receipt includes the run, operation, attempt number and revision, plus a provider ID if available.

```jsonl
{"event":"run_opened","run":"CLI-DEMO/r1","base":"<full base SHA>","ticket":"CLI-DEMO","at":"<UTC>"}
{"event":"phase_complete","run":"CLI-DEMO/r1","phase":"plan","artifact":"plan.md","at":"<UTC>"}
{"event":"request_sent","run":"CLI-DEMO/r1","operation":"request-review","revision":"<full head SHA>","attempt":1,"provider_id":"<receipt>","at":"<UTC>"}
```

Before a phase transition, reconcile its ledger entry with the actual artifact, required evidence and revision. A partial file or completion event alone cannot unlock the next phase. During recovery, first verify run, task, actual checkout, current revision, returned worker evidence and outstanding external receipts. If a complete valid artifact survived without its event, append a recovery event and the missing completion once. If an event lacks its artifact, log the discrepancy as a fault, append a hold, and reconstruct from original evidence or repeat the phase. Preserve the earlier event and the recovery trail. Stop at the earliest incomplete dependency, keep later outputs as historical, and revalidate them before reuse. Never initiate a second external request merely to reconstruct a missing local receipt. Record a new review round if content changed.

## Faults, triage and rule approval

At discovery append a `fault_found` object to `faults.jsonl` with run, stable ID (`<ticket>-r<N>-f<K>`), discovery phase, source ID, revision, observation and evidence. For each unique provider finding, retain the review/comment ID and original head. Link duplicate reports to the existing record. Later append acceptance or rejection, correction and verification evidence, and attribution to the earliest phase that could reasonably have caught an accepted fault. Give the criterion or document available at that phase and explain the judgment. Use `unknown` with the missing evidence when attribution is genuinely unresolved.

At retrospective, enumerate **all** discovered IDs, including declined, duplicated, deferred and fixed items. Give every ID a dated triage row keyed by run and ID. Record the code/test correction separately from the process decision: existing control sufficient, test added, new instruction proposed, or deferred to a named owner. Supply wording and scope for a proposed instruction. Record owner approval before editing a skill, then tag the edit with its qualified fault ID. A regression test can be the complete corrective action. Summarize ticket, delivery level, exact revision, executed checks, remaining checks, faults and next owner in `retro.md`.

## Tabletop exercise at factory creation

The following three cases exercised the written decisions against hypothetical records. They did not invoke Click, CI, hooks or a reviewer. The IDs below belong to this tabletop only.

| Injected state | Decision walked through | Expected evidence after recovery |
| --- | --- | --- |
| `CLI-DEMO/r1` interrupted after a valid `plan.md` was saved, before its completion event. | Verify ticket, revision, criteria and test mapping. Append a recovery note and the missing plan completion once. Resume implementation. | One completion for the recovered plan. No second task dispatch for any already outstanding work. |
| A review ledger entry claims completion but `review/round-1/decisions.md` is missing. | Log `CLI-DEMO-r1-f1` at discovery and hold delivery. Recover the decision from verified evidence or repeat review in a new round. | Historical event remains, a repair event references the recovered decision and revision, and retrospective lists `f1`. Earliest detection is the review transition. Triage retains the existing artifact check. |
| A PR reviewer observes error text going to stdout after a patch passed a combined-output assertion. | At `monitor` log `CLI-DEMO-r1-f2` with the comment and head. Accept in round 2, attach the expected stderr contract from intake. Attribute to `plan` because its test mapping omitted stream identity. Worker adds a stream-specific regression and fixes the output destination. Review the new head in round 3. | Triage for `CLI-DEMO/r1` records corrected code/test separately from the proposal “For tickets specifying a stream, map the criterion to a separate stdout or stderr assertion.” Record the proposal as pending owner approval; tag a future approved edit `[CLI-DEMO-r1-f2]`. |
