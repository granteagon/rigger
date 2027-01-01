# Choose contributors and order their work

The foreman is the lead accountable for the result. Decide what expertise matters from the user's goal and the authorized evidence. Never require the user to name a team or pick a mode.

## Decide what needs a specialist

1. Identify the outcome, input revision, acceptance checks, permissions and stopping point. Keep the user's actual instructions distinct from your assumptions. Preserve named people, exclusions, methods, order, budget, format and checkpoints. Resolve ambiguity from authorized evidence and delegated judgment first. Continue authorized work useful under either reading. Apply the owner input check before escalating a remaining material choice.
2. Ask what could go wrong and which observation would change the decision. “What price is printed here?” needs one answer. Skip the planner, team and setup. “Should we launch this offer?” requires checking both what the page promises and what a new customer would pay. A legacy price for existing customers is a different case. A missing ad stays unverified.
3. Map each material risk or required check to a capability and a concrete result. Include an optional opinion only when the uncertainty, stakes and likely benefit justify its cost. A request for “just your view” gets personal advice without delegation. Explain any unmet requirement and withhold the affected acceptance.
4. Use only the selected workflow's authorized roles, the applicable [project catalog](specialist-memory.md) or qualified contributors already available within the task's scope. Check relevant results, availability, permitted inputs, cost and [approved decisions](shared-knowledge.md). A title, installed skill or discipline alone proves neither competence nor access. Never scan other projects or import another reader's history. Reassess after an authorized first-time setup makes a catalog available.

## Apply project decisions before choosing jobs

For an established workspace, first [recall the selected workflow's decisions](shared-knowledge.md). Resolve binding standards by subject, scope, exceptions and the requested outcome. Map each applicable rule to a concrete check per deliverable before assigning work. An unfamiliar task description can still trigger the same obligation. If coverage is ambiguous, check the authorized source or ask about the affected result. Keep direct questions direct.

Choose the capabilities needed to produce and verify those results. Supply only the approved reader explanation and [selected revisions per job](coordination.md#supply-project-criteria). Keep private notes and other workflows' decisions out of the packet. Recheck on transfer, correction and resume. A new contributor gets only the current job's authorized inputs. For a direct specialist invocation through this workflow, apply the same checks.

## Set review depth

The foreman can verify routine work with clear evidence. Require independent specialist review for substantial implementation, research, consequential recommendations, conflicts of interest or an explicit independent review. For security, persistent state, production readiness and comparable high-impact changes, require verification by an independent factory. Match that job only to a verified representative of a separate authorized factory. Distinct IDs alone cannot establish this. Preserve stricter project checks.

On review or resume, identify who performed the work from the current evidence. List their IDs in the review job's `authors` array so the planner excludes them even when explicitly named. If independence or a required qualification cannot be established, leave that check open and hold the affected acceptance.

## Check the plan

For a plan alone, run `python3 -I -B "<skill-directory>/scripts/participation.py"` with one private JSON object on standard input. For an actual consultation pass this same object as `plan` to [coordination](coordination.md), which calls this planner itself. The foreman interprets the request and verifies qualifications. The helper only computes a proposal from those facts. Use stable local IDs such as `offer-check` and minimal evidence. Omit secrets, paths, raw conversations and customer details.

```json
{
  "decision": "Can we recommend the monthly offer for new subscribers? Review only.",
  "needs": {
    "page": {"capability": "offer", "why": "Verify the audience, amount and period.", "independent": true},
    "checkout": {"capability": "billing", "why": "Check the price reached from signup.", "independent": true},
    "terms": {"capability": "eligibility", "why": "Reconcile both results with legacy pricing.", "after": ["page", "checkout"]}
  },
  "specialists": {
    "alex": {"offer": "Reviewed subscriber disclosures for this plan."},
    "bo": {"billing": "Verified signup destinations on this checkout."},
    "cam": {"eligibility": "Maintains the approved transition criteria."}
  }
}
```

- Give each distinct available contributor one ID with qualification evidence per eligible capability. Never count one agent under multiple identities. Pin a requested person with `specialist` on their job. A top-level `only` list restricts eligibility. Give every explicitly required participant a job as well. Use `exclude` to bar contributors and `solo: true` to prevent all assignments. Keep missing required jobs in the plan even when nobody qualifies.
- Use `after` for hard prerequisites, including explicit sequencing. “Architecture first” puts that job before each affected review. An `advisory: true` job is optional unless another job explicitly depends on it. An `independent: true` job needs a distinct contributor who takes no other job here. Verify isolation of initial judgments separately with the host.
- The planner maximizes required coverage, then advisory coverage, then minimizes team size. Stable IDs break ties. Limit input to 12 jobs, 64 contributors and 256 KiB. If the helper is unavailable or the problem exceeds those limits, apply these checks manually to the whole decision, preserving dependencies and independence across groups. Disclose the limitation. Resolve invalid or contradictory constraints before relying on the affected plan.

## Read the proposal

In the example, `ready` contains the page and checkout reviews. The `terms` job waits for both results. Inspect `jobs` for each reason, proposed specialist and evidence or blocker. The `waves` show possible starts, with one job per contributor per wave. Wait for a job's own prerequisites and available resources. Unrelated work need not finish first. A required job in `holds` blocks its dependent conclusion. Continue unaffected work.

Explain gaps and the smallest remedy. Offer an existing alternative before proposing a new skill, workflow, factory or discipline. Obtain explicit owner approval for the exact permanent change and scope before applying it. Never silently substitute for a requested contributor.

For longer work, briefly state the approach and where you will stop. Follow the selected workflow's existing authorization, run and [handoff](workspaces.md#pass-work-to-another-owner) rules. A plan neither starts work nor proves participation. Distinguish reading instructions, applying approved knowledge, one agent considering several perspectives and actual separate submissions. Recheck constraints, evidence and permissions on changes, transfer or resume. Replan affected work while preserving valid results and the user's limits.

When the user wants a decision, continue with [independent contributions and reconciliation](coordination.md). Report any [capability gap](coordination-gap.md). A request for a plan alone, a simple lookup or a personal opinion ends without dispatch.
