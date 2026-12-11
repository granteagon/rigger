# What travels with a ticket

The **builder** inspects a repository once to create or revise its workflow. The **generated delivery skill** guides an orchestrator through one ticket. The **run folder** records one attempt at that ticket. You can inspect the generated workflow before authorizing a coding task.

| Stage | What the orchestrator records | Click example |
| --- | --- | --- |
| Intake and plan | Base revision, delivery boundary, source of each criterion, and its test. For UI work, link the precise design frame and state. | [How two invocations became acceptance criteria](../examples/click/evidence/runs/2971/r1/plan.md) |
| Work | The patch identity, commands, environment, and observed red and green results. | [Wheel tests and typing results](../examples/click/evidence/runs/2971/r1/implementation.md) |
| Review | Findings and decisions for a particular revision, retained by round. | [What the reviewer observed](../examples/click/evidence/runs/2971/r1/review/round-1/findings.md) |
| Deliver and monitor | What was handed off, who can release it, and which signals were actually observed. | [Local delivery](../examples/click/evidence/runs/2971/r1/delivery.md) and [monitor record](../examples/click/evidence/runs/2971/r1/monitor.md) |
| Retrospective | Each fault's disposition and the evidence for any proposed process edit. | [Why the prefix finding led to no new rule](../examples/click/evidence/runs/2971/r1/retro.md) |

## Hand a Jira ticket to the factory

A developer starts with `$rigger ${your_ticket}`. On the first ticket, Rigger creates the repository’s factory, binds it to the available Jira reader, and uses it immediately. On later tickets it reuses the existing factory. The orchestrator reads the issue, comments and linked material, then advances through the configured gates.

Suppose the ticket requests a **Retry** button for failed imports. The first implementation pass exposes a specific case: an import can fail after saving some rows. The tests can pass for fresh imports while the team still needs to decide what a retry means. After checking the ticket and prior decisions, the orchestrator saves the patch and sends the developer a question:

> **Q1 · Retry behavior** — If an import fails after saving 30 of 100 rows, should Retry resume at row 31, or replay all 100 with duplicate protection? The answer determines which recovery test we need.

The developer can forward that question as written. When they return with “Q1: resume at row 31,” the orchestrator opens the same run, records the decision, revises the acceptance criterion and verifies the partial-import case. If this class of omission recurs, the retrospective can propose an approved first-pass check for partially completed operations. The answer about row 31 stays scoped to this ticket. This example illustrates a team using Jira; the public Click replay uses a GitHub issue.

## Ownership and recovery

Workers get a scoped task, worktree, branch, relevant skills, and a way to return evidence. The orchestrator writes the canonical run folder and shared memory. Save each phase output when the phase ends. Append a completion event after verifying the artifact. On resume, reconcile the latest event with its actual file and revision before dispatching another operation.

## What becomes a rule?

A finding identifies where a problem surfaced. The retrospective asks which earlier phase had both the information and the responsibility to catch it. If planning missed a documented requirement, change the plan template. If the plan captured it but the test did not exercise it, strengthen verification. An approved skill edit carries the fault ID. An out-of-scope observation can close with a recorded decision.

[Builder's example run-folder contract](../skills/rigger/references/run-folder.md) · [Click's generated contract](../examples/click/click-cli-delivery/references/run-folder.md)
