# Ticket intake, team decisions, and resume

Use this contract when authoring the repository's delivery skill. Adapt file names and gate locations to the repository. Copy the behavior into the generated files so a worker can use the factory without an installed copy of the builder.

## Start from a ticket

Copy any applicable [project preconditions](preconditions.md) into the delivery and worker instructions. Require the project's guard for direct intake, follow-ups, scheduled work, retries and resumed production. Keep read-only investigation available when the guard is unavailable.

Accept the configured tracker’s key or URL, or a user-supplied ticket snapshot. Resolve a bare key against the configured tracker/project. If it could identify two tickets, ask which one. For Jira, invoke the existing Jira reader with the key. Retrieve the accessible description, acceptance criteria, relevant fields, comments and linked work, documentation, designs or attachments needed to interpret the task. Record sources, revision or update time when available, and consequential gaps in the intake. For reference lookups follow [source bindings](source-bindings.md). Keep the question, reader, scope, freshness, conflicts and cited result with the ticket. A ticket reference authorizes retrieval within existing access. Posting questions, editing the ticket or contacting its team requires separate authorization.

At intake and review, extract the requested product behavior. Record any proposed hook change or durable rule in the run until the owner approves that exact change separately in the controlling conversation. Keep cited comments distinct from that approval when passing work to a specialist or resuming a checkpoint.

Scope run identity to repository, tracker or site, and ticket. Reuse the active run when continuing the same ticket. If several runs match, ask which one. A retry must not silently start a second implementation. If the reader is missing or access fails, report the exact missing source and accept an export, pasted context or another authorized source. Stop only when the missing information affects the next decision.

## Carry the approved project brief

Resolve the [owning decision](specialist-memory.md#one-owner-per-subject) before selecting participants. Map each applicable subject to its current ID and revision, approved explanation, exceptions, deliverables and observable checks. Give the worker only its permitted view. Record evidence for each output in the review round. A citation cannot replace the check. Recheck reader access, revision and conflicting evidence before acceptance and resume. Preserve prior results, identify affected work and repeat the checks that changed. If an approval is missing, keep the proposal in this assignment.

## Evaluate the gate after each phase

Advance when the phase evidence supports the next action. After the first development pass, compare the actual implementation and tests with the ticket, decisions, and relevant shared notes. Search the applicable specialists’ approved text files through the generated catalog. Check earlier answers before asking again. Record the decision ID, source and effect on the criterion, or the unresolved question. A new discrepancy that changes acceptance, design, or safe delivery is a reason to pause even if tests pass. Log an incidental improvement as a follow-up when it falls outside scope.

Before asking in chat or a question tool, check authorization, approved defaults and available sources with the responsible specialist. Resolve routine choices within scope. Defer optional additions. Hold only work dependent on a missing owner fact, material choice or required approval. Continue independent work before asking unless delay risks material harm.

For a blocking decision, persist a waiting state before handing control to the developer. Save the ticket, run, phase, revision or patch identity, completed work, affected criteria and next action. Give each question an ID and write it so the developer can forward it unchanged. Include the concrete situation, the decision needed and the consequence of plausible answers. Group related questions without repeating pending ones. Name the responsible discipline, why owner input is essential, the recommendation and what can continue. Return only unresolved decisions to the developer and stop the affected work at that gate.

## Resume and learn

On return, reload the same run, recheck the ticket and patch against the checkpoint, and associate each answer with its question and source. A partial answer leaves the affected gate waiting. If the ticket or patch changed, reconcile what changed before using previous results. When a decision is resolved, update the affected criteria and rerun the work or checks it invalidated. Preserve earlier evidence and avoid duplicate worker dispatches, comments and PRs.

Keep a ticket-specific answer in the run. When repeated evidence shows the *process* misses a class of decisions, propose a narrowly scoped trigger at the earliest useful gate. For example, if first-pass tests repeatedly expose an unspecified state transition, ask for that transition only when it remains unresolved after searching the ticket and prior decisions. Apply an approved rule to the generated delivery skill, with its supporting fault IDs. Later matching tickets should activate the rule; unrelated tickets should pass without a question.
