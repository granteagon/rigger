# What travels with a ticket

Each attempt gets a private run folder. Use it to check what the assistant decided, what it tested and where to resume.

## Give Rigger a ticket

Open your project and describe the fix. If the details are already in Jira, give Rigger the ticket key or URL.

> $rigger Fix the Retry button on failed imports.

On the first ticket, Rigger sets up a **factory** for the project. It brings together the skills, sources and checks the work needs. Later tickets reuse it.

Suppose the import saved some rows before it failed. Rigger checks the spec and past decisions. If they leave the retry behavior open, Rigger saves the work and asks you.

> If the import saved 30 of 100 rows, should Retry start at row 31 or retry all 100 and skip duplicates?

Reply “Start at row 31.” Rigger picks up the work and tests that the first 30 rows appear exactly once. The answer applies only to this ticket. You can separately approve a check for partial failures on future tickets.

## Check the evidence at each stage

The links below show the records from a separate Click bug fix.

| Stage | What the orchestrator records | Click example |
| --- | --- | --- |
| Intake and plan | Base revision, delivery boundary, source of each criterion, and its test. For UI work, link the precise design frame and state. | [How two invocations became acceptance criteria](../examples/click/evidence/runs/2971/r1/plan.md) |
| Work | The patch identity, commands, environment, and observed red and green results. | [Wheel tests and typing results](../examples/click/evidence/runs/2971/r1/implementation.md) |
| Review | Findings and decisions for a particular revision, retained by round. | [What the reviewer observed](../examples/click/evidence/runs/2971/r1/review/round-1/findings.md) |
| Deliver and monitor | What was handed off, who can release it, and which signals were actually observed. | [Local delivery](../examples/click/evidence/runs/2971/r1/delivery.md) and [monitor record](../examples/click/evidence/runs/2971/r1/monitor.md) |
| Retrospective | Each fault's disposition and the evidence for any proposed process edit. | [Why the prefix finding led to no new rule](../examples/click/evidence/runs/2971/r1/retro.md) |

## Ownership and recovery

Rigger assigns each worker a task, the skills to use and a place to work. It checks that each phase’s output exists before recording completion. When you resume, it checks the saved work against the last recorded revision.

## What becomes a rule?

Rigger looks for the first step that could have caught the problem. If the plan missed a requirement, it can propose a planning check. If a test missed a bug, it can improve that test. The owner decides whether a proposed rule should apply to future tickets.

[Builder's example run-folder contract](../skills/rigger/references/run-folder.md) · [Click's generated contract](../examples/click/click-cli-delivery/references/run-folder.md)
