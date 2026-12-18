# Updates and recovery

Core is the installed builder. A factory is the workflow you keep in a project. You can update either one independently. Core 1.1.0 keeps repository factory contract 2.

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

| Request | Result |
| --- | --- |
| `$rigger version` | Offline version and selected factory format |
| `$rigger check` | Latest stable release, installed file differences, installer conflicts, compatibility and release link |
| `$rigger notices on` | Opt in to an anonymous weekly check during normal use |
| `$rigger notices off` | Delete the local preference and cache, stopping checks |

Notices are off by default and require Unix file locking through Python’s `fcntl` module. During ordinary work the agent checks at most once in seven days and shows a new release once. The user-wide cache is `~/.rigger/notices.json`. Nothing runs in the background. A network failure skips the reminder. Manual checks work independently. Release lookups use public GitHub endpoints without sending project information, personal instructions or credentials. GitHub can observe the request, including your IP address. A local or development build without a matching release cannot be verified automatically.

## Replace Core

1. Ask for `$rigger update`. Read the proposed versions, file list, release notes and full commit ID. Preview never installs anything.
2. To install that exact release, ask for `$rigger update --apply <commit>` using the ID shown. If it changed, review again. A modified installation, unsupported source or invalid download stops the operation.
3. Restart your agent. Run `$rigger version` and verify your personal commands. For recovery use `$rigger rollback` from the same installation. It works offline and refuses to discard subsequent edits. A switch interrupted before its installer record was saved can be recovered the same way.

Core verifies stable release metadata, the tag commit, archive revision, manifest and Git tree against the public GitHub repository over HTTPS. This trusts that repository and GitHub. It does not verify an independent publisher signature. A private backup and transaction record live under `~/.rigger/updates/` keyed by installation path. Keep the backup if manual repair is needed. The update also prints the path to an independent recovery helper before switching. If the installed command is unavailable, run `python3 -I -B "/path/shown/by/the/update/rollback.py"` using that private copy. It operates on the latest transaction for the original installation. If an installer mutex remains after a hard interruption, first verify no installer is active. Resolve the stale lock with the skills CLI before retrying recovery. Never remove an active installer lock.

Maintenance requires Python 3.9 or newer. Automatic package replacement requires an atomic directory exchange on macOS or Linux. It supports clean manual copies in a directory named `rigger` and canonical, unpinned GitHub installations in `.agents/skills/rigger` with a v3 global lock (including XDG state) or v2 project lock. Separate client copies and subagent installs can share one lock. Update them together through the installer. Other installer layouts, forks, pinned releases and unsupported filesystems need manual review. Use only the trusted installed skill, never an arbitrary project-supplied updater.

## Upgrade one factory

Run `$rigger upgrade --preview` inside its Git checkout. Inspect the private diff. The change normalizes legacy paths with known anchors, records the Core version and adds a portable checkpoint and approval reminder. It leaves specialist catalogs, custom bindings and private data in place. An ambiguous binding, missing catalog, altered managed section or newer contract blocks migration.

Use `$rigger upgrade` to apply after review. To bind the request to a specific preview use `$rigger upgrade --apply <digest>`. Applying and reversing changes require atomic file exchange on macOS or Linux. The helper verifies a private snapshot under the Git common directory in `rigger/upgrades/` before writing. Team definitions remain local changes for normal review. Repeat the preview to confirm the factory is current.

Use `$rigger upgrade --rollback` in the same worktree to reverse the latest factory change or recover an interrupted application. It checks the affected files before restoring them. A later edit to either file requires manual reconciliation. New work in other files, including runs, decisions and proposals, survives rollback. Core remains installed.
