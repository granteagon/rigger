# Repository factory lifecycle

When the owner selects a Blueprint for a checkout, follow [personal skill choices](profiles.md) before proposing bindings. Record only reviewed choices with their triggers in the private catalog. Recheck them during planning and dispatch. A library install never configures this checkout.

Treat setup, upgrade, and share as natural-language intents after `$rigger`. A bare ticket means build if missing, then run. Setup only builds. Upgrade only reconciles. Share prepares an inspectable local change for team use.

For multiple practices sharing a checkout or work spanning several repositories, use the optional [workspace procedure](workspaces.md). A workspace does not replace this clone's pointer. Keep historical runs with their original factory.

## Resolve the factory

Resolve paths from the target checkout. For Git use `git rev-parse --show-toplevel` and `git rev-parse --path-format=absolute --git-common-dir`. The private state directory is `<common-dir>/rigger/`. This is outside Git's tracked tree, shared by linked worktrees and isolated per clone, even for repositories with the same name or ticket key. Never search sibling repositories or register their specialist skills globally. For a new task from supplied material use [ordinary tasks](ordinary-tasks.md). Leave existing non-Git projects at their recorded private paths, including directories keyed by a digest of the canonical project path. Resolve worktree code and team skills from the active checkout on each invocation.

1. Read private `factory.json` when present. It records contract version (currently 2), mode, active delivery skill, specialist catalog and data root. Use relative paths anchored to the private state or the current checkout and identify the anchor. Verify the target files exist and correspond to this checkout. Reconcile a stale pointer against the active layout.
2. Without a pointer, discover an existing project delivery skill in the active team layout or a partial private factory under `<state>/skills/`. Reuse its mode, runs and local edits. A legacy factory without a version remains runnable. Offer an explicit upgrade for missing specialist memory. When a private and team factory both match and the active choice is unknown, resolve the choice with the user before writing.
3. For a new factory default to private. Put its delivery and specialist definitions under `<state>/skills/` and its run, raw feedback and triage files under `<state>/data/`. Load private skills by path on every invocation. For explicit team setup put portable skills under the repo's supported discovery layout, usually `.agents/skills/`. In both modes raw evidence stays private by default. For linked worktrees, associate the active run with its worktree, branch and revision. Allocate run folders exclusively and serialize edits to common state or shared decisions.
4. Generate or bind specialists, verify discovery, resolve each memory link from its consuming skill and exercise a search. Write the pointer atomically after the factory is usable. A failure before that point must leave the previous usable pointer intact. Report mode, paths, bindings and any instructional gates. Private files are local to this clone and disappear if its Git directory is removed.

## Preview project knowledge in this checkout

For an existing repository, run `python3 -I -B "<skill-directory>/scripts/project_brief.py" repository` from the selected checkout. No input or write is needed. It locates the delivery skill, approved catalog and private data root. Resolve `state` under the common Git directory's `rigger` folder and `checkout` under the current worktree. The helper checks these paths and leaves legacy bindings unchanged. On missing, linked or ambiguous state, use the resolution procedure above. Do not create a workspace, import decisions or guess another clone during discovery.

Read the selected catalog within the current reader's permissions. Follow [decision ownership](specialist-memory.md#one-owner-per-subject) even when setup starts from advice. Keep a preview transient. Only a specifically approved factory revision or upgrade can change existing instructions. An update to Core alone leaves factories intact. For team sharing, inspect the actual staged files for private references, approval receipts, transcripts and local paths. A generic lookup procedure can travel without its records.

## Pointer format

Write `factory.json` in this shape. The anchors are `state` (the private Rigger directory) and `checkout` (the active worktree root). A team factory uses the checkout anchor for its delivery skill and catalog. New runs use private state. Optional `legacy_data_roots` entries use the same path object. Keep the base revision in the delivery definition or as additional pointer metadata.

```json
{
  "contract_version": 2,
  "mode": "private",
  "delivery_skill": {"anchor": "state", "path": "skills/project-delivery/SKILL.md"},
  "specialist_catalog": {"anchor": "state", "path": "skills/project-delivery/catalog.md"},
  "data_root": {"anchor": "state", "path": "data"},
  "legacy_data_roots": []
}
```

For an older pointer with plain path strings, resolve its recorded base before checking the files. Normalize it on explicit upgrade. Keep a later, unsupported contract version intact. If the current worktree lacks a selected team definition, report the missing binding before changing shared state. Give private state user-only filesystem permissions where supported. A Git metadata folder prevents accidental staging but filesystem access still follows the operating system’s permissions.

## Upgrade in place

Use the [maintenance procedure](maintenance.md#factory-upgrades) for preview, explicit application and recovery. Before an explicit upgrade, compare the installed builder contract with the actual factory, including unversioned ones. Inspect active checkpoints and the project's custom rules, external bindings and memory owners. Merge missing capabilities at their existing paths. Keep decision IDs, local rules, permissions, approvals, unresolved proposals and run history intact. Keep older runs resumable at their recorded paths. Reuse compatible specialist skills. Leave user-owned skills outside the factory untouched and bind them with local adapters if needed. Resolve conflicting edits with the owner. Validate catalog paths, a search, and an existing checkpoint if present before recording the new version. A repeat upgrade with the same inputs should produce no changes. Updating the installed Rigger package alone does not rewrite generated factories.

## Share with the team

On first use of a team factory from a fresh clone, initialize its missing private data and private decision files locally. Resolve global reader dependencies on this machine. A colleague can use the team definitions without access to the author’s private files.

On `$rigger share`, prepare team-discoverable copies of the delivery skill, necessary specialist definitions, catalog and explicitly team-approved decisions. Default to sharing definitions only. Inspect definitions as well as records for private names, quotes, local paths, embedded instructions derived from private feedback and inaccessible dependencies. Rewrite paths for a clean clone. Use portable source references for shared decisions. Keep raw chat, private skills, runs, credentials, receipts and triage in private storage. List omitted dependencies and bind a portable fallback where needed. Merge an existing team factory without replacing its customizations. Leave the result as a local diff for review. Keep private mode active until the user chooses team mode. Changing back to private makes a private working copy and preserves already tracked team files. No mode switch revokes prior disclosure or grants permission to publish.

On `$rigger use team mode` validate the team definitions and select them in the private pointer. On `$rigger use private mode` select the existing private copy or create one. Record the definition path and data root in new checkpoints so an in-flight run keeps its original binding across a mode change. Never broaden a decision’s audience as a side effect of switching modes.
