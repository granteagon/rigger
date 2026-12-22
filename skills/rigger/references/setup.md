# Optional setup

For bare `$rigger setup`, use `python3 -I -B "<skill-directory>/scripts/setup.py" options`. Lead with “Give me one task and the material to use.” Offer to [talk through a project](advisor.md), describe a repeatable outcome, browse the [installed starters](starters.md), or skip. No account, company, project or sign-in is needed. A task goes straight to [ordinary work](ordinary-tasks.md). Skip or cancel ends setup without creating a workspace. Without Python, offer one task or explain the local setup requirement.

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
