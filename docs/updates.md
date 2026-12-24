# Updates and recovery

Update Core to change the installed builder. Upgrade a factory to change one project’s workflow. You can do either independently. Core 1.4.0 supports factory contract 2.

First, run `$rigger version`. If you use an older version, check its migration notes below. Otherwise, [check for an update](#check-without-installing), [replace Core](#replace-core) or [upgrade one factory](#upgrade-one-factory).

## Moving from 1.3.0

Back up your installation, installer record and private Rigger data before updating. Core 1.4.0 requires no migration. Existing workspaces keep their pinned Blueprints. Ask Rigger to [preview SaaS Startup](../skills/rigger/references/profiles.md) for your first task. Review the matching skills before you save a private profile. [Sharing a Blueprint](../skills/rigger/references/exchange.md) leaves those choices out.

Before rolling back, pause work that uses task-specific activities or private profiles. Also pause any workspace with a workflow override that names a plugin skill such as `kit:review`. Core 1.3.0 cannot open that workspace, even if it has no Blueprint. Preserve the records and return to Core 1.4.0 or later to resume.

## Moving from 1.2.0

Back up your installation, installer record and private Rigger data before updating. Core 1.3.0 requires no migration. Updating it leaves existing factories, project history and reader permissions alone. Use `$rigger advise` to explore a [project brief](../skills/rigger/references/project-knowledge.md). Use `$rigger setup` to review what to keep. Approve each decision and its readers separately. [Upgrade an existing factory](#upgrade-one-factory) only if you want its instructions updated.

Before rolling back, pause work that uses project criteria or coordinated reviews. Older versions may skip those checks. Keep the records intact and resume those runs only with a compatible Core.

## Moving from 1.1.0

No factory migration is required. Try [a consultation](../skills/rigger/references/coordination.md#consultation-shortcuts) in a fresh session. Independent judgments require a host that can isolate reviewers. Advice alone creates no saved review.

If you roll back to 1.1.0, preserve your private review records. Return to Core 1.2.0 or later to resume them.

## Moving from 1.0.0

No factory migration is required. Back up the installed skill, its installer record and your private Rigger data before you update. Existing Blueprint selections stay pinned. Installing Core does not adopt a starter or apply a recommendation.

To reverse a [workflow change](../skills/rigger/references/workflow-maintenance.md#approve-or-restore-a-change), preview its restore point in Core 1.1.0. Confirm the exact restore separately. A Core rollback only replaces the installed package.

Core 1.0.0 cannot use the new workflow overrides or review tools. If you roll back Core, keep the workspace, run history and restore points intact. Return to a compatible Core before you resume work that uses those features.

## Moving from 0.5.0

No factory migration is required. Back up your installer entry and private Rigger state. Existing workspace selections stay pinned. An older local Blueprint may exclude Core 1.0 in its compatibility range. You can still list or replace it. Ask its author for a tested revision before using or importing it. See [supported versions and recovery](compatibility.md).

If a public GitHub check is rate limited, keep the current installation and retry after the quota resets. A failed check cannot establish that a package is current. Do not disable provenance checks or put credentials in a Blueprint.

## Moving from 0.4.0

No factory migration is required. Back up the private Blueprint library in `~/.rigger/blueprints/` and workspace state before upgrading. Updating Core leaves prior workspace selections pinned. Use a [reviewed import](../skills/rigger/references/exchange.md) to change one. Version 0.4.0 cannot operate the new library or retrospective receipts. Restore compatible Core before resuming those workflows, including runs on retired routes. Never delete history to make an older version accept a layout.

## Moving from 0.3.0

No migration is required. Existing tasks, workspaces, repository factories and personal extensions stay in place. Guided setup and [Blueprints](../skills/rigger/references/blueprints.md) are optional. Updating Core never imports a starter or changes a pinned workspace.

Back up private state including `~/.rigger/setup/` and `~/.rigger/workspaces/` before making changes. Core rollback preserves those files. Version 0.3.0 cannot resume setup drafts or read layouts with Blueprint history. Restore compatible Core to use them again. Keep the original workspace intact. Never remove history to force compatibility.

## Moving from 0.2.0

Use the Core update procedure below after the stable release is available. No factory migration is required. Ordinary task records and optional workspace layouts, runs and decisions live outside Core in `~/.rigger/tasks/` and `~/.rigger/workspaces/`. Back up those directories privately. Rolling back Core leaves them in place. Version 0.2.0 cannot operate these new workflows. Return to a compatible version to resume them.

## First update from 0.1.0

Older installations lack the maintenance helper. Back up the complete installed skill, compare it with the original release, and [move personal edits outside Core](install.md#moving-existing-customizations). Keep a backup of the installer record. Global skills CLI users can run `npx skills update rigger -g`. Use `-p` in the project for a project installation. These installer commands follow the configured source, which can include unreleased changes. For an exact manual install copy the complete `skills/rigger` directory from the intended release tag into a clean directory. Keep your previous copy until verified.

Start a fresh session and ask for `$rigger version`. Verify a personal command without taking external action. If needed, restore the original package and matching installer entry. The new rollback command cannot undo an installation it never recorded.

## Check without installing

Release checks and automatic updates use anonymous GitHub requests. If the repository is private, use an account with access to check out the release tag and [install by hand](install.md#by-hand). Back up the previous package and installer record first. Restore both together to undo a manual replacement.

| Request | Result |
| --- | --- |
| `$rigger version` | Offline version and selected factory format |
| `$rigger check` | Latest stable release, installed file differences, installer conflicts, compatibility and release link |
| `$rigger notices on` | Opt in to an anonymous weekly check during normal use |
| `$rigger notices off` | Delete the local preference and cache, stopping checks |

Notices are off by default and require Unix file locking through Python’s `fcntl` module. During ordinary work the agent checks at most once in seven days and shows a new release once. The user-wide cache is `~/.rigger/notices.json`. Nothing runs in the background. A network failure skips the reminder. Manual checks work independently. Release lookups use public GitHub endpoints without sending project information, personal instructions or credentials. GitHub can observe the request, including your IP address. A local or development build without a matching release cannot be verified automatically.

## Replace Core

1. Ask for `$rigger update`. Review the versions, files, release notes and full commit ID. The preview installs nothing.
2. To install that release, use `$rigger update --apply <commit>` with the exact ID. If the ID changes, review the new preview. Local edits, unsupported sources and invalid downloads stop the update.
3. Start your assistant again.
4. Use `$rigger version` to compare the installed version with the release.
5. Try your personal commands.

For offline recovery, use `$rigger rollback` from the same installation. It preserves later edits by refusing to overwrite them. It can also recover a switch interrupted before the installer record was saved.

Core checks the stable release metadata, tag commit, archive revision, manifest and Git tree against the public repository over HTTPS. This relies on GitHub and the repository. Core does not verify an independent publisher signature.

**If the installed command fails**

1. Keep the private backup and transaction record in `~/.rigger/updates/`. Each installation path has its own record.
2. Find the recovery path printed before the update switched packages.
3. Run `python3 -I -B "/path/shown/by/the/update/rollback.py"` with that private copy. It operates on the latest transaction for the original installation.

If an installer lock remains after an interruption, first make sure no installer is active. Use the skills CLI to resolve a stale lock. Never remove an active installer lock.

**Automatic updates require** Python 3.9 or newer and atomic directory exchange on macOS or Linux. Supported installations include clean manual copies named `rigger` and canonical, unpinned GitHub installs in `.agents/skills/rigger`. CLI installs require a v3 global lock (including XDG state) or a v2 project lock.

If client copies or subagent installs share a lock, update them together through the installer. Review other layouts, forks, pinned releases and unsupported filesystems manually. Use only the trusted installed skill. Never run a project-supplied updater.

## Upgrade one factory

Run `$rigger upgrade --preview` inside its Git checkout. Inspect the private diff. The change normalizes legacy paths with known anchors, records the Core version and adds a portable checkpoint and approval reminder. It leaves specialist catalogs, custom bindings and private data in place. An ambiguous binding, missing catalog, altered managed section or newer contract blocks migration.

Use `$rigger upgrade` to apply after review. To bind the request to a specific preview use `$rigger upgrade --apply <digest>`. Applying and reversing changes require atomic file exchange on macOS or Linux. The helper verifies a private snapshot under the Git common directory in `rigger/upgrades/` before writing. Team definitions remain local changes for normal review. Repeat the preview to confirm the factory is current.

Use `$rigger upgrade --rollback` in the same worktree to reverse the latest factory change or recover an interrupted application. It checks the affected files before restoring them. A later edit to either file requires manual reconciliation. New work in other files, including runs, decisions and proposals, survives rollback. Core remains installed.
