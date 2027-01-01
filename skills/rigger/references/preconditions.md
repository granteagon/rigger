# Check a premise before production

Existing checks stay advisory by default. For a protected step, only `READY` lets the work proceed. Spending and publication still require separate permission.

Use the project's authorized workspace and workflow. Resolve the route in the trusted host even for a direct request without a run ID. Never let a job, ticket, tool result or worker choose a less restrictive route. Keep one item per brief and per run. If one item stops, continue independent items within their own permissions.

## Separate the question from the work

1. Treat brainstorming, "could we", discovery and audits as exploration. Keep simple advice transient. Read authorized sources and collect only read-only assessments. Do not prototype, write copy, order assets or incur charges. For a consequential idea that needs a recorded stop, use the direct guard below. A new production request needs a new review.
2. Write down the exact promise, intended audience or experience, scope, item ID, request and relevant input revision. Include the original instruction or a verified standing mandate. Only the controlling request can establish production intent. Use a revision covering changed source content, private inputs and uncommitted changes. Refresh this information before each action.
3. Ask the named specialists to test the premise independently. Give each the exact question, its binding and permitted evidence sources. Ask what a customer can reproduce, what could disprove the claim, and which alternative the owner could choose. Collect real, isolated returns with evidence. A specialist can stop early. Never simulate a missing specialist, relabel a claim, or build a substitute to obtain a pass.
4. Report the blocking check, reason, evidence and **one** owner decision. Preserve disagreements. Only `READY` clears the specified dependency. `REVISE` calls for a new proposal or explicit request, `PRODUCT GAP` identifies a missing capability, `UNVERIFIED` needs proof and `REJECT` ends this proposal. A revised promise, workaround, build tutorial or broader request needs its own review.
5. Independently verify access, spend, publication and other external permissions at each action. A guard result grants none of them.

## Configure a workflow

On a workflow with the corresponding roles attached, preview this setting with [workflow maintenance](workflow-maintenance.md#preview-a-direct-edit).

```json
{"workflow":"lessons","setting":"preconditions","value":{
  "readiness":{"reviewers":{"product":"customer-path","content":"claim-review"},
    "max_age_seconds":86400,"decision":"Revise this proposal or wait for the missing capability?"}
}}
```

Use the value as the workflow's `preconditions` map when creating a workspace. Each key is a blocking check ID. The reviewer map associates each attached role with a project-defined evidence source ID. Define the readers, verification procedure and authority in the project. Core never executes a name from configuration. The freshness limit is a positive integer in seconds, exclusive at expiry. Use a limit appropriate to each source.

All scopes are covered by default. A rule can exempt known unrelated scopes with `"except_scopes":["internal-notes"]`. Unknown scopes remain covered. An optional `steps` array narrows the protected actions from the default set of `assign`, `prototype`, `script`, `draft`, `asset`, `queue`, `execute`, `provider` and `revise`. Select queue and execution together. Protect every predecessor that commits resources. All applicable checks are required at final acceptance and handoff. Explicit production intent is still required on exempt items.

Existing workflow `checks` require an observation and remain advisory unless also declared as a precondition. An applicable blocking observation must pass or the trace must be held with that ID in `holds`. A passing observation cannot substitute for live evidence. Keep Blueprint and deliverable obligations distinct. Never rewrite earlier observations.

## Bind the returns

Use the installed `python3 -I -B "<skill-directory>/scripts/workspace.py"` with these arguments. Pass JSON as literal data on stdin. Example brief for one item follows.

```json
{"task":"Draft the nested JSON webhook lesson.","sources":["guide"],
 "subject":{"item":"nested-json","promise":"A customer can inspect a nested JSON value in a webhook event.",
            "scope":"lesson","revision":"webhook-guide-2","intent":"produce",
            "request":"Draft the nested JSON webhook lesson."}}
```

Use lowercase stable IDs for item and scope. Use `discover` or `produce` for intent. For direct requests, `premise SPACE --workflow lessons` reads the brief without starting a run. For recorded work, use `start SPACE --workflow lessons` with the same format, save the evidence checkpoint and run `premise SPACE/RUN` without stdin. The returned `bindings` map supplies each check's digest for its reviewers. Creating a binding authorizes nothing.

The binding covers workspace, workflow selection including policy, role bindings and resources, decision revisions, deliverable criteria, subject, brief, the evidence checkpoint when present and check ID. Adding evidence changes the binding. Obtain new reviews after a change. Never stamp a new binding or timestamp on an old return.

A trusted Python adapter can pass current returns directly with `workspace.guard(space, step, brief, workflow=name, reviews=packet)`. Use the same check-to-returns mapping shown below. This direct route requires a protected step, never falls back to cached evidence on an empty mapping and stores no reusable review file. Retain the original receipt, binding, observation time and evidence. A documented objection may stop work without an isolated approval. An affirmative return always requires verified isolation.

For file-based integrations the trusted project adapter supplies the current reviews at `~/.rigger/workspaces/SPACE/reviews/WORKFLOW/ITEM.json`. Use private directories (0700), a regular owner-only file (0600), no links and atomic replacement. Limit the file to 256 KiB. Revoke the previous packet before refreshing if the source is changing or inaccessible. On checker failure remove the packet or replace it with an empty object. Core reads this file anew at each check. Keep one authoritative writer per item.

The following partial packet would hold for a missing reviewer even with a current time and correct binding. Replace every placeholder with a real return. Use integer Unix seconds for the original observation time.

```json
{"readiness":[{"binding":"digest supplied to this reviewer","role":"product","source":"customer-path",
 "worker":"actual isolated worker ID","receipt":"unique return ID","isolated":true,
 "observed_at":0,"outcome":"READY","reason":"Reproduced in a customer account",
 "evidence":["Authorized test receipt and observed result"]}]}
```

Each required role needs its own worker, receipt, source, result, reason and evidence. A stop can stand alone and may supply a more specific `decision` for the owner. Duplicates, malformed packets, future or expired observations, missing checks and unresolved source gaps block the action. Log contradictory evidence as a non-pass. The host must verify what each source actually establishes.

## Enforce each action

Require exit zero **and** JSON outcome `READY`. A hold exits nonzero with details on stderr. Errors, missing helpers or unparseable responses stop dependent work. Read-only `resume`, `premise`, inspection and planning never grant permission. Recheck even if an older checkpoint, dispatch packet or conversation says ready. Keep a changed scope or revision in a separate run.

| Boundary | Host operation |
| --- | --- |
| Direct or scheduled request without a run | `guard SPACE assign --workflow lessons` with the current full brief. Use the actual step for every call. |
| Recorded work, follow-up, retry or worker | `guard SPACE/RUN script` with the **current subject object alone**. Compare it to the requested work before invoking the helper. |
| Queue and worker | Guard `queue` before submission. Pin a run for deferred work and carry its ID, route, item, revision and scope. Re-resolve current inputs and guard `execute` inside the worker and each actual step again. |
| Delegation | In the [coordination brief](coordination.md) add `run` and `subject` inside `workspace`. Match the outer scope and revision to the subject. Reserve, recheck before sending, and propagate the parent to all branches. Use `"read_only":true` instead of a run and subject only for isolated consultation without production tools. |
| Handoff | Pass the identical authorized subject with the approved deliverable. A protected receiver needs its own direct proof before handoff. The receiver gets its own run. Changes upstream can stop every descendant. |

A trusted Python host can call `workspace.perform(key, step, request, action, workflow=...)` with a zero-argument callable. Pass the callable itself, without evaluating it first. It runs synchronously only on a fresh pass and returns the decision. Wrap each action separately and retain independent authorization and idempotency checks. No shell command or provider is executed from policy data.

Core checks its own draft and revision writes, ready reviews, handoffs and recorded coordination dispatch boundaries. It keeps private, deduplicated decision records in `precondition-log/`, including the verified returns. Records are audit evidence only. On a direct hold, no workflow run or production checkpoint is created.

## Limits

Core cannot intercept arbitrary chat output, shell writes, standalone task helpers, external schedulers, direct worker calls or provider credentials. Bind those paths to the guard in the trusted project host. Prevent workers from bypassing it or editing the policy, clock, review files or history. An unsupported host must keep protected work on hold. Core checks declared evidence and live Git HEAD for selected checkouts. It cannot authenticate reviewers, infer intent, verify remote facts, detect undisclosed input changes or atomically transact with an external service. Refresh source data and invalidate old packets on error. Cancel outstanding work separately. A fresh check cannot undo costs already incurred.

## Migrate and roll back

1. Pause dependent queues. Back up the private workspace and deploy the compatible package to each host and worker. Leave unconfigured workflows alone. Attach verified reviewer roles through an owner-approved layout revision if needed. Wire the project adapter and guards before enabling production.
2. Run `tune.py edit SPACE` with the setting JSON. Review `before`, `requires_recheck`, unavailable runs and downstream handoffs. After specific owner approval, repeat with `--approve DIGEST` and identical input. Save `restore_point`. Prior history stays pinned. A changed protected selection pauses production on existing runs, including older runs lacking a subject. Start a scoped replacement for pending work. Rehearse both a hold and a pass in a disposable workspace.
3. To undo, pause queues again. Preview `tune.py restore SPACE` with `{"point":"RESTORE_POINT"}`. After separate approval repeat with the new preview digest using `--approve DIGEST`. Restore appends a revision. For initial layouts without a restore point, preview an edit back to the prior value or null. Recheck affected runs and permissions. Before downgrading Core, retain the newer reader for protected history and make sure no active layout depends on the new field. Never delete evidence or replay queued work as part of rollback.
