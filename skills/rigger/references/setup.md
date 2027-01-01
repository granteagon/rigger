# Optional setup

For an explicit personal Blueprint, use [the private profile](profiles.md) before previewing a layout. Recheck the skills on resume.

For bare `$rigger setup`, use `python3 -I -B "<skill-directory>/scripts/setup.py" options`. Lead with “Give me one task and the material to use.” Offer to [talk through a project](advisor.md), describe a repeatable outcome, browse the [installed starters](starters.md), or skip. No account, company, project or sign-in is needed. A task goes straight to [ordinary work](ordinary-tasks.md). Skip or cancel ends setup without creating a workspace. Without Python, offer one task or explain the local setup requirement.

## Offer activation

During setup explain [activation](activation.md) in one line. Recommend Conversation for related follow-ups. Offer Explicit for one turn at a time and Project for applicable work across chats. Give the current client's activation command. Mention skip for a single request and pause until resume. Off selects Explicit. On restores the previous automatic mode. Keep Conversation if skipped. Preserve an existing choice. Separate the preference from optional client integration. Setup approval alone never installs a hook.

## Reuse the project review

For project setup use [project discovery](project-knowledge.md#choose-the-depth) once, directly or through the advisor. If the owner already gave the objective or selected a review depth, honor it. Carry a prior draft forward in the conversation. Recheck the project, source revisions, decisions and permitted readers before relying on it. Reopen only material changes. Keep the draft outside every setup packet, including pause. An explicitly saved choice can resume without its transient brief. Explain that limit when pausing.

For an existing workspace, preserve the layout when only reviewing knowledge. Use its current reader view and offer the proposed knowledge separately. Never recreate a factory to fill a gap. For a selected repository, [locate its existing catalog](factory-lifecycle.md#preview-project-knowledge-in-this-checkout). Keep discovery transient and use the owning specialist file for separately approved local decisions.

## Show the choice

If the user is starting a project or wants help choosing, offer “Tell me what you want to do and I'll suggest a setup.” Use the [project advisor](advisor.md) for that choice. Return here with the selected packet for a fresh preview. Keep direct choices and ordinary tasks short.

Pass JSON on stdin. Keep the working directory unchanged. Use `preview` with one of these packets.

```json
{"choice":{"outcome":"Make a weekly menu from my pantry notes"}}
```

```json
{"choice":{"starters":["packing","customer-care"]},"skills":{"table-reader":"local-reader"},"connections":["orders"]}
```

Use a short private description without secrets. Optional `space` inside the choice targets an existing workspace. Omit it for a new one. Verify local skill IDs and available source labels per the [Blueprint guide](blueprints.md). Never invent inventory. A free-text choice creates a single workflow that takes supplied material.

Show what each workflow does, its first task, source questions, reused skills, new skills needed, optional gaps, missing connections, conflicts, privacy and approvals. No skills are installed. Offer smaller choices when blocked. A preview ends here. Only after explicit confirmation of this plan, run `apply DIGEST` with the same packet. A rejected digest needs a fresh review. Return the workspace ID. Starting work, granting access, taking external actions and retaining lessons are separate decisions.

## Leave and return

Only when asked to save, send just the inner choice to `pause`. Return its private draft ID. This stores the choice in the owner's home without inventory or permissions. Use `resume ID` with freshly verified inventory on stdin (or `{}`). Review the new preview and use `apply DIGEST --draft ID` only on confirmation with the same inventory. A draft remains reusable until the user discards it with `cancel ID`. Discarding it removes only the draft. It cannot undo an applied layout.

## Grow later

Use [workspace structure](workspaces.md#show-the-structure) to read the selected workspace. To group related factories, propose adding only a `discipline` to each selected factory, for example `{"owner":"Local owner","discipline":"home"}`. Before confirmation, explain that a discipline change alters who can see scoped decisions. Finish active work first or start a new run afterward. On approval pass the complete updated definition to `workspace.py revise SPACE CURRENT_REVISION`. Keep all original IDs, owners and Blueprint history. Earlier runs remain readable against their pinned layout. A changed reader context blocks further saves to those runs.

## Keep selected project knowledge

Once the workspace exists, offer a separate [decision review](shared-knowledge.md#from-a-project-brief) for the selected entries. Show what will change for each reader. The owner can edit, defer, decline, use an exception for this task alone or approve the exact permanent change. Saving a layout never saves a brief. Leave workspaces without retained knowledge usable.

For an established project, show the current brief from authorized workflow recall and dated observations from the selected sources. Label observations with their date and freshness. Identify disputed subjects, open research questions and coverage gaps separately. Keep raw discovery outside the workspace. Confirm what actually changed by checking the approved reader view.

## Offer a check-in

After guided setup establishes the goal and selects a project, offer [Project Health Review](ways-of-working.md#choose-a-review) once. “Would you like a project health review that flags what’s stuck and which goals are at risk? Ask anytime, or choose a weekly, monthly or quarterly review when you return.” Default to on demand. Skip on direct tasks, cancellation, demos, a prior choice or an explicit skip. Never bundle reviews with layout approval or a saved draft.
