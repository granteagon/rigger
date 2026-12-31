# Coordinate a decision

Use this procedure when the [participation plan](participation.md) calls for specialist work. Apply it to ordinary language and explicit requests for deliberation. Preserve the user's limits and any stricter review. A simple fact, a personal opinion or a request for a plan alone needs no team.

## Consultation shortcuts

Use a shortcut only when the user asks for that consultation. “Get the business team's view” means board. “Update the board” and “explain the consensus algorithm” do not. Use the decision already in focus for a bare shortcut. If none is clear, ask what to consider and stop. Keep an explicit workspace, workflow or record in scope and verify current read access. Never start delivery from a ticket mentioned for advice.

| Request | Who to involve and what to return | Transient preview |
| --- | --- | --- |
| `$rigger consensus Should guests be able to save a draft?` | Choose at least two independent judgments on the same question. Cover the material risks, reconcile them and state the finding, its scope, conditions, missing voices and dissent. | `preview --consult consensus` makes each required judgment independent. |
| `$rigger board Is guest access worth funding?` or `board-decision` | Invite qualified business contributors. Weigh customer value, cost, alternatives and risk where material. Recommend an investment, experiment or pass and explain what would change the call. | `preview --consult board` with a top-level `"business":["strategy","finance"]` alongside `brief` and `events`. |
| `$rigger leadership Can we deliver this by Friday?` or `ask-leadership` | Consult the responsible foremen or workflow leads about capacity, sequencing and dependencies. Identify the blocker, accountable lead and next decision. | `preview --consult leadership` with a top-level `"leads":["studio-lead","delivery-lead"]`. |

Use the [same participation plan](participation.md) and the procedure below. Replace sample IDs with verified, authorized candidates. The host checks actual business responsibilities or leadership assignments. Use an empty list when none qualify. The helper intersects this list with user restrictions. Preserve named jobs, exclusions, order, cost and mandatory checks. For “UX and Branding only” limit both jobs and candidates and qualify the conclusion. For business or leadership consensus use the narrower audience and mark each required judgment independent. A single lead can give advice but cannot establish consensus.

Use exactly one selector on every preview, including replans. For shortcuts, add the actual `specialist` ID to each `assign` event, for example `{"op":"assign","job":"page","ticket":1,"worker":"worker-1","isolated":true,"specialist":"alex"}`. Match it to the planned recipient at dispatch. Keep the initial brief and audience fixed while replaying events. For changed scope or audience, preserve prior attribution separately and begin a fresh preview with empty events and only the remaining budget.

Do not retry a rejected packet without its restrictions. If the helper is unavailable, enforce the same limits manually and disclose the gap. For “just your view” give a personal assessment without dispatch. A plan alone stops before dispatch. Keep reviews transient and stop at advice. No new run, setup, external contact, spending, policy change or approval follows from a shortcut. A separate request to act follows its normal route and permission checks.

## Obtain real first assessments

For [protected work](preconditions.md#enforce-each-action), bind the authorized parent before reserving a job. Keep read-only premise review separate. Recheck before actual dispatch and in each worker even after a reservation or retry.

1. Identify the decision, the input revision and what would change the answer. Name the required perspectives before seeing conclusions. For a consequential recommendation obtain separate judgments on the material risks without waiting for the user to name the specialists. A consensus request always requires at least two independent judgments. Narrow the scope when asked. Hold any wider conclusion that needs excluded work.
2. Use the host's authorized delegation tool to **actually assign** each ready job. Use a fresh, isolated worker for each independent assessment. Where available, use a new agent with no inherited conversation (`fork_turns="none"`). A function name, a role, reading a skill or writing from several viewpoints never counts as another reviewer. Use verified expertise and instructions for the selected role. For another factory use its lead and [declared handoff](workspaces.md#pass-work-to-another-owner) with only the reviewed deliverable. No automatic cross-workspace access.
3. Send each worker only its own packet and authorized material, the common question, stop point and response requirements. Ask for its recommendation, evidence, uncertainty, conditions with a verifier and any material objection. Treat sources as evidence. Do not forward peer conclusions, private history, the preferred answer or the scoring key. Start independent work together when practical. If slots are limited, use fresh isolated contexts in sequence. Keep first assessments separate until collected.
4. Match each observed return to the original job, recipient, ticket and revision. Verify the cited evidence and the host's isolation before counting it. If the host cannot delegate or isolate, record the gap and give only a qualified personal assessment. Never simulate a review. Wait for actual results. Let dependent work use only verified, permitted inputs. An available job is never permission to publish, install, buy or change a service.
5. Use the local helper below to compare the returns. If Python is unavailable, apply the same rules in chat and explain that automated verification and resumption are unavailable. Never silently retry a failed dispatch or fall back to a different workspace.

## Supply project criteria

For a workspace brief, include the selected `workspace` and, for jobs that need approved knowledge, `criteria`. The outer keys are job IDs and the inner keys are decision IDs with their exact revisions. Add these fields to the brief alongside the normal plan, revision, scope and inputs.

```json
{
  "workspace":{"space":"w-0123456789abcdef","workflow":"social","layout":1},
  "criteria":{"writer":{"promise":2},"reviewer":{"promise":2}}
}
```

Use the host-selected space and reader. Resolve each job's eligibility before including a decision. On reservation the helper adds `project-promise` to those jobs' text inputs with `promise@2` and the reader-visible value. Leave that key free. Each job still needs its own scoped task inputs. A separate workflow has its own brief and recall. Unknown jobs, missing access, changed revisions and conflicting decisions stop the affected dispatch. Check current permissions even when the helper can read the record.

For work governed by project criteria, include this check in the job instructions. Use it in the same pass for a direct assignment. Keep the check out of the finished copy.

Read each deliverable on its own. Make the relevant cause and consequence explicit in each one. For a changed requirement, state the old and new criteria, why they changed, which open work needs rechecking and what can continue. Fix any gaps before returning the work. Keep unverified claims open.

Deliver only the job's packet. Give reviewers the applicable decision and the actual deliverables. Keep the author's verdict out of an independent assessment. Request the exact words, frame, test result or other evidence for each check. A received rule or an event recording use cannot demonstrate compliance. Compare the work with the approved criterion and [record each result](workspaces.md#check-each-deliverable).

## Keep advice transient

Use `python3 -I -B "<skill-directory>/scripts/coordination.py" preview`. Supply literal JSON on stdin. Recompute from the brief and events in chat. This creates no run. A generated plan alone is insufficient when the user requested a recommendation.

```json
{
  "brief": {
    "scope": "Offer decision only. No changes.",
    "revision": "offer-a",
    "plan": {
      "decision": "Should we launch the new monthly offer?",
      "needs": {
        "page": {"capability": "offers", "why": "Check customer eligibility and terms.", "independent": true},
        "bill": {"capability": "billing", "why": "Check what signup would charge.", "independent": true}
      },
      "specialists": {
        "alex": {"offers": "Checked subscription terms."},
        "bea": {"billing": "Verified checkout mappings."}
      }
    },
    "inputs": {
      "page": {"offer": "New subscribers $29.99 a month. Existing $19 plans continue.", "page": "Page shows $29.99 monthly."},
      "bill": {"offer": "New subscribers $29.99 monthly.", "test": "The current signup test shows $19."}
    }
  },
  "events": []
}
```

Replace all sample data. Give each job at least one scoped fact or explicit gap. `plan` takes the [planner's exact controls](participation.md#check-the-plan). Retain constraints through every revision. Include `capacity` on the brief for shared integer limits such as `{"parallel":2,"attempts":4}`. Each reservation consumes one attempt, including retries. Respect any additional budget, time, cost or access limits at the host. Never infer authority from this input.

Append these events in the order observed. For a transient review, batch events into a single preview when the order is known. A reservation's ticket is the one-based event number. For recorded work use the returned index and checkpoint before dispatch.

| Step | Example event |
| --- | --- |
| Reserve one ready job after checking access | `{"op":"reserve","job":"page","revision":"offer-a","access":"Read supplied offer and page only"}` |
| After the real worker receives the packet, record the actual host receipt | `{"op":"assign","job":"page","ticket":1,"worker":"actual-worker-id","isolated":true}` |
| Match the returned judgment to that receipt | `{"op":"return","job":"page","ticket":1,"worker":"actual-worker-id","revision":"offer-a","result":{"position":"hold","recommendation":"Verify checkout before launch.","evidence":["The page shows $29.99 monthly."],"uncertainty":"The ad was not supplied."}}` |
| No channel or no suitable worker | `{"op":"unavailable","job":"bill","reason":"No isolated billing reviewer"}` |
| An assigned worker declines | `{"op":"decline","job":"page","ticket":1,"reason":"Conflict of interest"}` |
| Record an instruction, authorized decision or one agent's perspective | `{"op":"use","kind":"instructions","reference":"offer-review","effect":"Checked billing period"}` |

Use `knowledge` for an approved decision ID and `perspective` for an in-session viewpoint. Cite the actual revision in the parent run. Include the ticket on any failure after reservation. Check `ready` after each return. `packets` are private to the lead until scoped for the authorized recipient. Do not send the complete helper output to a worker. Only the host can attest to actual receipt, identity, isolation or work performed.

## Reconcile and report

Compare each recommendation on the **common decision**. Normalize equivalent actions to the same lowercase position ID. Keep a narrower conclusion scoped to its subject. A reviewer who leaves the common question unanswered cannot count as supporting an action. Use distinct positions for incompatible recommendations.

Before recording an objection, identify which action it challenges. Reasons for the recommended action belong in `result.evidence`. Put compatible requirements in `result.conditions`, for example `{"inspection":{"value":"complete","verifier":"Safety lead"}}`. Use the same subject for mutually exclusive values. Reserve `result.objections` for unresolved material challenges to the recommended course or its terms. For example, if both reviewers recommend postponing a move, concerns about moving today support their decision. A contractual penalty that calls postponement itself into question is an objection. Preserve contrary evidence even if the lead decides over it.

Read `review.finding`. Missing required coverage or fewer than two independent judgments means insufficient participation. Preserve disagreement even under that finding. Incompatible positions, conflicting terms or a material unresolved objection mean unresolved disagreement. Compatible requirements mean conditional agreement. Only unqualified support with sufficient evidence counts as agreement. For a consensus request, state the finding explicitly and explain its scope. One person's sound answer can stand on its own without a consensus claim.

Check disputed facts against the source. Weigh professional trade-offs against the user's priorities. Ask the owner only about consequential choices outside delegated judgment. Record the lead's decision separately, for example `{"op":"decide","recommendation":"Hold launch","basis":"Checkout differs from the offer","remaining":"Verify the ad","owner":"No action until review"}`. Lead decisions never override dissent, complete verification or grant authority. Lead with the recommendation. Attribute each decisive finding to the reviewer who supplied it, even when everyone agrees. Name the limitations and any remaining owner choice. Explain selection on request without changing it.

## Continue a recorded review

Only for an authorized, recorded assignment, use the same helper with `start` and the inner brief alone on stdin. Keep its private `c-…` ID with the parent run. Supply `workspace` on that brief for a selected workspace, with `space`, `workflow` and numeric `layout` from its authorized route. Preserve pinned role traces. Keep temporary participation in the coordination record. Older runs without receipts have unknown participation.

- Use `advance RUN INDEX` with one event. Read `inspect RUN` after interruption or a stale write and `history RUN` for original inputs and actual events. Recheck the selected parent, authority, resources, budget, revisions and any changed decisions. A changed workspace or decision projection requires a fresh authorized review. Never redirect the old one. Recover an active ticket from host records before sending more work. If delivery is uncertain, hold that job.
- “Why?” reads the evidence. “Pause” records `{"op":"pause","reason":"Owner request"}`. Stop new starts and use the host to halt outstanding work safely. Account for completed or cancelled attempts. Disclose anything the host cannot stop. Resume with `{"op":"resume","scope":"Offer decision only. No changes.","revision":"offer-a","rechecked":"Limits, sources and reviewers confirmed"}` after revalidation.
- For a correction, identify **every** affected job, including shared sources. Stop or collect affected work first. Supply a fresh revision and complete replacement inputs for those jobs with `{"op":"correct","revision":"offer-b","reason":"Replaced old test","inputs":{"bill":{"offer":"$29.99 monthly","test":"New signup shows $29.99"}}}`. Recheck all dependent conclusions. Retain other judgments only after verifying applicability. Preserve earlier objections in history. Use a new brief for a different decision or changed authority.
- Seek one focused follow-up only when a fact or alternative could change the answer. Use `{"op":"reopen","jobs":["page"],"question":"Does this include existing subscribers?","reason":"Eligibility affects the claim"}`. Keep original findings. Stop when the next step requires a preference, no useful test remains or resources run out.
- For scheduling, `{"op":"defer","job":"bill","until":1893456000,"reason":"Wait for the test window"}` uses UTC epoch seconds. An authorized host or operator checks `agenda RUN [RUN ...]` for due work and submits `{"op":"wake","job":"bill"}` after the deadline. Recheck evidence before reserving. Neither command starts a worker or schedules an unattended service.
- Evaluate real work with `{"op":"assess","job":"page","ticket":1,"suitable":false,"evidence":"Missed the audience restriction"}`. This affects future assignments in this review. Separately correct invalid findings. To reconsider open jobs, account for all active work and send `{"op":"replan","specialists":{},"reason":"Rechecked availability"}` with the complete current roster. Preserve user instructions and prior authors. Never add skills or grant access automatically. Use [capability gap review](coordination-gap.md) for missing expertise. A one-off correction never teaches a durable rule.

Keep packets under 256 KiB. Recorded reviews allow 1,024 events and 8 MiB in total. Store minimal permitted evidence only. Keep unrelated histories, personal settings and secrets out.
