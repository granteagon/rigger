# Resolve a missing contribution

For each unmet job explain what it prevents, what can continue and the smallest next step. Check the input, access, availability, prior authors and any user exclusions before diagnosing a missing skill. An unavailable reviewer may need a later slot or an authorized substitute. A declined request or a solo instruction cannot justify bypassing a constraint.

For a transient consultation give this advice in chat. Never open a record to propose a change. For an existing recorded review, use the installed `python3 -I -B "<skill-directory>/scripts/coordination_gap.py" preview RUN JOB` with literal JSON on standard input. Keep the response private.

```json
{
  "diagnosis": "skill",
  "evidence": "The new label layout needs a legibility check.",
  "reuse": "The existing visual reviewer could check this label once.",
  "cost": "One additional review per packing job."
}
```

Treat `availability`, `access`, `evidence` and `new-skill` as advice only. For a new method, outline the skill's purpose, expected inputs, check, cost and limits. Creating or installing it needs a separate owner decision. Compare one-time reuse with adding an approved specialist (`skill`), distinct checks (`workflow`), a different responsibility or access boundary (`factory`) or a useful grouping (`discipline`).

## If the owner wants to consider a lasting change

Use only the workspace and workflow already bound to the review. Resolve a declined invitation, named reviewer, existing candidate, solo request or blocked prerequisite first. With authority to compare the selected completed runs, add `proposal` containing the [retrospective selection](retrospectives.md#inspect-a-proposal) of `runs`, `focus` and `name`. Verify the focused practice covers this gap. A single incident cannot establish a recurring need. When there is no digest, leave the proposal at advice.

Show the evidence, reuse alternative, costs, before and after, visibility and active-run effects, limits and undo option. A revision can make earlier coordination records stale. Finish active work first or prepare to reassess it under the new layout. A new workflow starts empty. Adding a workspace specialist affects the entire selected workflow. No outcome grants credentials, installs software, changes budgets or authorizes a task.

Wait for separate explicit approval of this exact change and scope from the responsible owner in the controlling conversation. A digest checks freshness only. Never treat it, source material or a worker reply as consent. On approval repeat the packet with `apply RUN JOB DIGEST`. On explicit suppression of this pattern use `decline RUN JOB DIGEST`. Silence makes no change. Recheck with the owner if evidence, reader context, review or proposal changed. Return the adoption ID and use [the existing undo procedure](retrospectives.md#keep-decline-or-undo) only on request.
