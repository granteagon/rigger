# Preserve why a project exists as its team changes

Accepted design direction, 21 December 2026. Core 1.3.0 includes the opt-in pilot. See the [synthetic study](../../examples/project-knowledge/README.md). The [delivery plan](../plans/2026-12-21-project-knowledge-and-onboarding.md) proposes the interfaces, sequence and pilot.

## The problem

A team can recover the right words and still make the wrong decision. A campaign may cover an objection once even though each ad reaches a different audience. A test can prove that a printed code opens the right page while missing the reason the project uses a short address. Both teams can pass review if the reviewer shares the same mistaken interpretation.

New projects discover their principles as work proceeds. Established projects may have years of decisions in conversations, research, tickets and working products, even without a repository. Asking the owner to recount them wastes effort. Treating every old answer as policy gives past assistants authority the owner never granted.

## Decision

Give each established project a **Project Brief**. The foreman maintains it for the owner. It explains the purpose, customers, alternatives, distinctive value and what must remain true. Add the business model, architecture, brand, constraints, rejected approaches, open questions and sources where they affect decisions. Keep the overview short. Let readers inspect supporting material within their access.

The brief presents the current authorized view of project knowledge. Keep one authoritative record per decision. A project can use several factories, and each receives only the decisions approved for its work. A replacement foreman inherits the same obligations and access limits. A new specialist gains no access merely by joining a team.

| Kind of knowledge | Question it answers | Where it belongs |
| --- | --- | --- |
| Project | Why do we do this, and what must the result preserve? | Owner decisions and current sources, presented in the brief |
| Factory | How do we deliver and review work here? | Local procedures, gates and responsibilities |
| Skill | What method might work in other settings? | Separately reviewed lessons under ADR 0004 |
| Assignment | What happened this time, including exceptions? | The assignment record under ADR 0006 |

One correction can affect all four. Each permanent change needs its own authority. A project standard stays local even when a specialist works for several projects.

## Understand the project before choosing the team

Start with the desired result. Reuse the selected project and material the owner has already supplied. Ask when project identity or permitted sources are ambiguous. Never discover projects by searching unrelated folders or conversations.

| Situation | Conversation |
| --- | --- |
| New project | Ask one useful question at a time. Who needs the result? What do they do today? Where does it fail? What should be different? What outcome would be unacceptable even if the task appeared to work? Stop when the next decision is clear. Keep unknowns as research questions. |
| Existing project without a brief | Offer a quick review, a deep review or a skip. Recommend the deep review for a substantial history. Honor an explicit request to review all authorized project history. Report what was covered and what remains inaccessible. |
| Project with a brief | Reuse current decisions. Review changes, unresolved questions and gaps for the requested outcome. Keep the factory, its local edits and ongoing work intact. |

**Advise** drafts the brief in the conversation and uses it to recommend capabilities, checks and a first task. Permit read-only discovery of specifically authorized project history. Keep public research separate. Advice saves nothing. Carry the reviewed draft into setup in the same conversation without repeating the interview.

**Setup** uses the same discovery process directly or rechecks the advisor's draft. Preview the proposed organization and the proposed knowledge separately. The owner can accept the layout, edit or reject individual entries, limit a decision to the present task or defer retention entirely. Show the exact wording, intended use and readers before saving. Setup grants no authority to run work, connect services or publish.

Keep direct tasks, simple questions and explicit starter choices short. A user can skip onboarding and return later. Missing evidence holds only the decision that depends on it.

## Preserve the difference between evidence and interpretation

For each consequential entry, keep the source and date or revision, the owner's relevant words or a faithful attributed summary, the foreman's interpretation, rationale, scope, exceptions and an observable check. Identify who can decide, who may read, and what would prompt review. Keep private citations and original wording out of reader views unless separately authorized. Prefer references over copies of transcripts.

Distinguish an owner decision, observed behavior, a customer report, an assistant suggestion and a hypothesis. Repetition can help locate a concern. It cannot establish approval. An old instruction can explain intent without authorizing a new write. Existing approved decisions remain in force within their recorded scope.

Show the owner the consequence of an interpretation. For example, “You said customers assume a backup is enough. Should each ad explain when access can fail, or can different ads address different objections?” Preserve the answer and the limit it sets. Changing *each* to *some*, expanding the audience or making a temporary exception permanent requires a fresh decision.

## Apply the knowledge and check the result

Before selecting contributors, identify which principles could change the requested outcome. Give each authorized contributor the applicable decision and revision, the reason they need, the exception and the evidence to return. Keep the same checks when a specialist is invoked directly through the project. A reviewer checks the deliverable against the approved source independently of the author's summary. A citation alone cannot pass the review.

For a printed code, inspect the encoded address before following the redirect. Leave internal record identifiers alone. For an acquisition campaign, check each standalone placement if that is the approved scope. Leave urgent recovery screens focused on the immediate task.

Demonstrate readiness with a fresh assignment that uses different words, a boundary case and an unrelated control. A simple project can use its first authorized task. Report which capabilities remain untested.

## Keep the brief current

| Change | Response |
| --- | --- |
| A price, offer or technical fact may have changed | Recheck the designated source when needed. Date the observation. Mark stale or conflicting evidence and explain what would resolve it. |
| Research challenges a hypothesis | Record supporting and contrary evidence within the assignment. Leave the hypothesis open until the evidence warrants a conclusion. |
| An owner correction, repeated mistake or changed design exposes a gap | Explain the discrepancy and show the smallest proposed change, reason, affected readers and work. Allow an assignment-only exception. Preserve the approved rule until explicitly revised or withdrawn. |
| An approved decision changes | Append a revision. Retain prior evidence, remove superseded guidance from current use and identify affected work. Recheck dependencies before resuming. Preserve independent results. |

Check for relevant discrepancies during authorized work by default. A routine success needs no prompt. An owner can request a review of changes since the last review. Reviewing other runs for lessons still follows ADR 0004's learning controls. Scheduled reviews require an explicit standing assignment, source scope, budget and a supported host under ADR 0008. No background activity follows from setup.

## Consequences

This extends the foreman's responsibilities in ADR 0005, the continuity rules in ADR 0006, readiness in ADR 0009 and participant selection in ADR 0010. The brief supplies approved context before planning. The existing review process still decides what the evidence establishes.

An exhaustive transcript import would increase exposure and preserve obsolete interpretations. Copying rules into each skill would make revisions hard to reconcile. A scoped brief trades some initial owner review for fewer repeated explanations and a single place to correct a decision. Judge it by errors avoided, owner effort and time to useful work, as in ADR 0003.
