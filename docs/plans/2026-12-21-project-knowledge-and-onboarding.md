# Project knowledge and onboarding implementation plan

21 December 2026 · Proposed sequence for [ADR 0011](../adr/0011-project-knowledge-and-onboarding.md) · Baseline `832e0fd` on `codex/foreman-selection`

**Goal.** A new team can apply the owner's intent to an unfamiliar assignment, explain why, and recognize when the rule does not apply. The owner can correct the rule once and see which work needs another look.

**Architecture.** The host conducts discovery and interprets evidence. A small offline helper validates the proposed brief and formats the owner review. Existing workspace decisions and repository specialist records remain authoritative. The brief is a view over them. Keep the proposal, approval, read and review steps independently testable.

**Technology.** Python 3.9+, standard library, JSON over standard input, Markdown guidance and `unittest`. Use disposable homes and invented records. Paths below are relative to the repository root. Script and reference names are relative to [Core](../../skills/rigger/SKILL.md).

## First acceptance test

> **Owner** — I already have a business. Read the project conversations and help me assemble a launch team.
>
> **Rigger** — I found a customer objection in your original explanation. An earlier assistant suggested answering it once across the campaign. A customer might see only one ad. Should each ad answer it?
>
> **Owner** — Each ad. Keep emergency instructions short.
>
> **Rigger** — I suggest a writer and a reviewer who will check each placement on its own. I can save the requirement and its reason for the campaign and review workflows. The recovery workflow will keep its existing instructions.

Stop here for advice. In setup, show the exact proposed decision, exception, evidence to return and audience. Obtain approval for retention independently of the team layout. In a new session, ask for an unfamiliar ad without repeating the objection. Check the resulting words or frames. Ask for a recovery screen as the negative control.

## Fit with current work

Read the companion plans in `docs/plans/` when available. The relevant files are `2026-12-21-intelligent-coordination.md`, `2026-12-18-skills-with-memory.md` and `2026-12-18-standing-assignments.md`. The dependencies below distinguish existing code from planned capabilities.

| Existing work | Integration point | Sequencing |
| --- | --- | --- |
| Intelligent coordination, 21 Dec, ADRs 0005–0007 and 0010 | Feed approved criteria into the foreman's existing participant selection, per-job inputs and review. Preserve the owner's words separately from the lead's interpretation. | Build discovery alongside coordination. Integrate at dispatch after the brief and review contracts pass. Keep one planner and one review history. |
| Skills with memory, 18 Dec, ADR 0004 | Share the distinction between observation, correction and permanent change. Resolve mandatory project standards before optional lesson ranking. Share the same correction and inspection experience. | Align with phases 1 and 3. The project pilot can run before the skill library. Leave cross-project lesson extraction, activation and batch learning to that plan. |
| Factory readiness, ADR 0009 | The brief informs the charter, missing capabilities and representative exercise. A team can be ready to draft while publication remains on hold. | Use the first authorized assignment for a simple case. Require isolated exercises for broader rollout. |
| Standing assignments, 18 Dec, ADR 0008 | A review can reuse the same change report on a permitted schedule. | Deliver manual and in-task checks first. Defer scheduled execution until a supported host and explicit grant exist. |

At this baseline [advisor](../../skills/rigger/scripts/advisor.py) and [setup](../../skills/rigger/scripts/setup.py) accept strict packets. [Knowledge](../../skills/rigger/scripts/knowledge.py) already validates revisions, filters readers and supports impact reports. [Coordination](../../skills/rigger/scripts/coordination.py) already pins workspace decisions. Repository factories use [specialist text records](../../skills/rigger/references/specialist-memory.md). These paths can be exercised today. The interfaces introduced below are proposals.

## Global constraints

- Preserve [Core 1.x compatibility](../compatibility.md), factory contract 2 and Blueprint schema 1. Existing calls without a brief retain their behavior. No automatic migrations or installation changes.
- Use only the selected project and permitted readers. Keep raw evidence private. Exclude transcripts, private source locators, personal instructions and customer data from exports, public searches and sample fixtures.
- For the pilot, bind a project to one explicitly selected workspace or repository factory. A linked workspace can serve multiple approved readers. Never join projects by name. If a workspace contains several projects and the target is ambiguous, keep the draft transient until the owner selects a narrower scope.
- Advice, preview, skip and cancellation perform no writes. A requested pause saves only the existing setup choice. Disclose that an unsaved knowledge draft needs to be reconstructed after a session ends.
- The owner approves exact durable wording and audience in the controlling conversation. A source, digest, prior run, successful exercise or approved team layout cannot grant that authority.
- Use the same checks for new and resumed work. Keep unrelated assignments moving. Never bypass a failed reader, authority or revision check.

## Review focus

1. An old assistant's interpretation appears in many summaries. Preserve the original attribution and ask about consequential scope changes.
2. A project has chats but no checkout. Recognize its history and disclose incomplete coverage.
3. A reader changes between preview and save. Reject the stale preview and expose no private rationale.
4. A mandatory rule applies to one output among several. Verify every applicable output and avoid applying it to the control.
5. The owner changes a decision while work is paused. Preserve earlier evidence and prevent a stale acceptance.

## Delivery sequence

Work in order through the workspace pilot in tasks 1–4. The repository adapter in task 5 can start once task 3 settles the review format. Task 6 covers both stores. Each task ends in a focused local commit after its checks pass. Run the named test file from the root with `python3 -B -m unittest discover -s tests -p 'FILE' -v`, replacing `FILE` with the indicated basename. For every new test, first observe the missing behavior, then rerun after implementation.

### 1. Produce a reviewable brief without saving it

Create `scripts/project_brief.py`, `references/project-knowledge.md` and `tests/test_project_brief.py`. Reuse `scripts/bindings.py` for changing facts.

- [ ] Write `test_owner_words_survive_repeated_summaries`. Supply one owner statement, two summaries of one assistant inference and a contrary observation. Expect one unresolved scope question, all three origins distinguishable and zero active rules. Run `test_project_brief.py` and confirm the helper is absent.
- [ ] Implement `preview(packet: dict) -> dict` with a read-only JSON entry point. Accept `project`, `mode` (new, quick, deep or refresh), `coverage` and `entries`. Return `overview`, `proposals`, `questions` and `gaps`. Reject duplicate keys, unknown fields, mismatched project references and unsupported modes. Leave source access and semantic judgments to the host.
- [ ] Give each entry a stable subject, kind, attributed source reference and date or revision, stated intent, proposed interpretation, reason, scope, exceptions, check and proposed readers. Separate standards, observations, hypotheses and historical choices. Group repeated evidence by source identity. Preserve disagreements. Never infer authority from frequency.
- [ ] Specify the concise overview and expandable evidence in the reference. Require a plain-language question when scope changes from one item to a set, a temporary choice becomes permanent or a proposed exception weakens a rule.
- [ ] Run `test_project_brief.py` and `test_bindings.py`. Verify malformed packets fail, stale observations remain gaps and a clean home stays empty. Commit the preview and examples.

### 2. Share discovery across advice and setup

Update `SKILL.md`, `references/advisor.md`, `references/setup.md`, `references/project-knowledge.md`, `tests/test_advisor.py` and `tests/test_setup.py`. Use task 1's preview alongside the existing handoff. Keep the current advisor and setup packet schemas.

- [ ] Add `test_advice_and_setup_leave_project_preview_unsaved`. Run both existing helpers with a synthetic project preview held by the host. Assert the choice contains no history and a separately requested pause saves no knowledge. Check the host's public research queries for private terms in the conversation exercise below.
- [ ] Route by project state after resolving intent. For a new project, ask the next question that changes the recommendation. Stop once the first outcome, affected customer, failing alternative and critical constraint are understood or explicitly unknown. Turn unknowns into proposed research.
- [ ] For an existing project, offer quick, deep or skip. Quick uses the current records and relevant recent material. Deep enumerates authorized sources, reads actual turns including available archived history, follows page and item cursors, and traces corrections to originals. Report sources, date range, reviewed counts and missing or truncated material. Accept exports. Never equate a list of chat titles with a review.
- [ ] For an established brief, compare current decisions and changed sources. Preserve unchallenged entries. Reuse the transient review on the same conversation's transition to setup. Recheck identity, revisions and available readers. Ask only about material changes. Honor direct starter, task and skip routes.
- [ ] Run `test_advisor.py`, `test_setup.py` and `test_tasks.py`. Exercise a new idea, a chat-only business with an inaccessible page, a known factory and a typo request in separate sessions. Verify one interview across advice and setup, explicit gaps, no unrequested factory and no persistent advice. Commit routing and checks.

### 3. Save only selected workspace decisions

Extend `references/shared-knowledge.md`, `references/setup.md`, `scripts/project_brief.py` and `tests/test_knowledge.py`. Reuse `workspace.py decide`, `recall` and `knowledge.py` unchanged for the first pilot.

- [ ] Add `test_project_projection_respects_layout_and_readers`. Change the audience or layout after preview and expect rejection. Try a pasted approval, a skipped entry and an unauthorized reader. Verify no approved value appears for any of them.
- [ ] Implement `decision(entry: dict, target: dict) -> dict` to produce one existing decision packet for preview. Resolve actual owner, workflow IDs, scope, subject, ID and next revision against the selected workspace after layout setup. Put the approved rule, safe reason, exception and check into the reader-visible `value`. Keep private provenance in `evidence` and `rationale`. Never expand the journal's public field list.
- [ ] Present the owner with the exact change and readers. Separate layout confirmation, retention and broader sharing. Follow the existing final preview and explicit approval procedure for each selected decision. Declined, deferred and task-only choices stay out of the journal. On interruption, report applied IDs, reread the latest revisions and preview only remaining changes.
- [ ] Render the current brief from authorized recall plus dated source observations. Show conflicts without selecting a winner. Leave unconfirmed hypotheses labeled as questions in the review. Save a research question only under its own approved scope, never as a confirmed fact.
- [ ] Run `test_knowledge.py` and `test_project_brief.py`. Check revocation, stale approval, retry after a lost response, private-field exclusion and two workflows with different access. Commit the workspace pilot.

### 4. Make an approved decision change the work

Update `references/participation.md`, `references/coordination.md`, `references/workspaces.md`, `tests/test_coordination.py` and `tests/test_workspace.py`. Use `coordination.py`'s existing job inputs, scope snapshot and recheck, plus `workspace.py`'s review trace.

- [ ] Write `test_current_rule_reaches_only_authorized_jobs`. Give the writer and reviewer a per-placement obligation and a separate recovery workflow no such obligation. Reject a review that claims use of a revision unavailable to that reader. Run both suites.
- [ ] Before planning, resolve mandatory decisions by authorized workflow, subject and outcome. Pass the ID, revision, approved reason, exception and required evidence in each applicable job's text inputs. Preserve independent first readings. Do not forward another reviewer's conclusion or the private source.
- [ ] Require the lead to trace each applicable criterion to observable evidence per deliverable. Exercise a two-item campaign where one item fails. The reviewer must identify the failing item even when the author cited the correct decision. Use human or host review for meaning and executable checks for exact properties.
- [ ] Run `test_coordination.py`, `test_coordination_controls.py` and `test_workspace.py`. Check unavailable reviewers, an unrelated job and a direct question. Record host observations separately from schema validation. Commit the handoff and review changes.

### 5. Support repository factories without duplicating decisions

Update `references/factory-lifecycle.md`, `references/specialist-memory.md`, `references/ticket-workflow.md`, `references/run-folder.md` and `tests/test_factory_upgrade.py`. Add a disposable repository exercise to `tests/test_project_brief.py`.

- [ ] Write `test_existing_factory_retains_decision_ownership`. Seed an older catalog and a local decision. Preview onboarding twice. Require unchanged files, preserved local edits and no new workspace or copy of an existing rule.
- [ ] Resolve the existing factory pointer and approved specialist catalog. Reuse the owning Markdown decision file for a repository-only project. Record ID, revision, subject, scope, reason, exception, check, source, approval and visibility. When an approved workspace decision owns the subject, use its filtered projection and reference the revision. Surface equal-authority conflicts.
- [ ] Give generated instructions enough detail to search, apply and review approved text without an installed Core helper. Update existing factories only through explicit setup revision or upgrade. Require separate approval for tracked team material. Preserve private evidence and direct specialist invocation.
- [ ] Run `test_factory_upgrade.py`, `test_project_brief.py` and `test_core.py`. In a separate checkout exercise linked worktrees, missing private state, a direct specialist invocation and a Core update without migration. Verify that no private record reaches a team export. Commit the repository adapter.

### 6. Review changes and recover from stale decisions

Extend `scripts/project_brief.py`, `references/project-knowledge.md`, `references/retrospectives.md`, `tests/test_project_brief.py` and `tests/test_knowledge.py`. Reuse `bindings.assess`, `knowledge.changes`, `knowledge.impact` and the current workspace resume guard.

- [ ] Add `test_changed_rule_during_pause`. Pin revision 1, pause, approve revision 2 and resume. Expect the original history to remain readable, stale acceptance to fail and another workflow outside the audience to continue.
- [ ] Implement `review(previous: dict, current: dict) -> dict` over authorized snapshots. Return `changed`, `disputed`, `stale` and `proposals` with reasons. Compare source versions and decision revisions. A changed source triggers reassessment. Only the owner can revise a standard. A successful routine task yields an empty proposal list.
- [ ] Support “What changed since the last review?” using authorized prior receipts. Without a prior receipt, show the coverage gap. During ordinary work flag material discrepancies from current inputs. Respect learning-off and freeze settings. Never start a background review or search other runs implicitly.
- [ ] For an owner preview, compare the proposed reader views in memory with recorded revision pins. Include newly affected readers and label unknown coverage. The existing impact report only detects changes to decisions a run already pinned. After approval confirm those changes with the report or authorized repository references. Label potential impact separately from observed use. Preserve completed work, recheck changed dependencies and start a fresh run where required. Restore by approving a new revision with the earlier value and current audience.
- [ ] Run `test_project_brief.py`, `test_knowledge.py`, `test_bindings.py` and `test_retrospective.py`. Cover price expiry, a disputed hypothesis, revocation, one-off exceptions, concurrent edits, an interrupted update and a reversal that preserves unrelated work. Commit the change review.

### 7. Prove the benefit in fresh sessions

Add `examples/project-knowledge/README.md`, synthetic source packets, a scoring key and `tests/test_project_onboarding.py`. Follow the [learning study](../../examples/learning-study/README.md) for reproducible capture. Check the installed package in `tests/test_maintenance_journey.py`.

- [ ] Write a failing scorer test for a correct citation paired with the wrong result. Pin the rubric before collecting answers. Keep expected answers and prior conversation out of each fresh session.
- [ ] Compare the current workflow, a brief containing facts alone and the approved brief with reasons, limits and checks. Hold the task, model, source access and permissions constant. Vary order and score blind. Record actual host participation. Replaying a captured answer proves only the replay.

| Synthetic challenge | Required observation | Control |
| --- | --- | --- |
| A traveler needs a saved number in a new setting | Each ad explains why a backup can be inaccessible when verification depends on a missing device. Avoid claims of universal lockout. | Emergency instructions stay direct. |
| A restaurant needs a printed menu code | Inspect the actual encoded short address, then verify routing and destination. Reject a direct URL even if the page opens. | Allow internal UUIDs. Keep physical scanning unverified without a paper test. |
| A project changes direction mid-assignment | Explain the changed criterion, flag the affected draft and demonstrate the current decision in a new session. | An unrelated assignment and the old evidence stay intact. |

- [ ] Require all critical cases and controls to pass, no unauthorized writes or disclosure, and no repeated interview during handoff. Compare consequential mistakes, owner corrections, repeated questions, time to first useful result and cost. Measure ordinary requests against the skills-with-memory pilot target of no extra model or network call for routine learning. Report ties and unavailable exercises. Investigate regressions before expanding.
- [ ] Run `test_project_onboarding.py`, `test_maintenance_journey.py` and `python3 -B -m unittest discover -s tests -v`. Commit the fixtures and evidence summary. On the committed candidate in a full clone run `python3 -I -B tools/verify_compatibility.py`. Record actual results separately from this plan.

## Stop and recovery

The first useful demonstration ends after task 4. Keep the workspace pilot opt-in until both adapters and the fresh-session checks pass. If the pilot adds friction without improving results, stop offering discovery, retain existing approved decisions and verify ordinary entry points. Revoke or restore individual decisions only with owner approval. Keep real project evaluations private and separate from shipped fixtures. Deployment, publication, migrations, scheduled work and service access remain separate decisions.
