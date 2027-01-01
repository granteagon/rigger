# Updates and recovery

Run `$rigger version` first. **Core** is the installed skill. A **factory** is one project’s workflow. Changing one leaves the other in place.

- [Update Core](#replace-core) or [undo a Core update](#undo-a-core-update).
- [Upgrade or restore one factory](#upgrade-one-factory) in its checkout.
- [Check your starting version](#version-notes) before switching versions. Factory contract 2 stays current.

## Check without installing

**Installed version** — `$rigger version` reads your copy offline.

**Available release** — From Core 0.2.0, `$rigger check` contacts GitHub to compare your copy with the latest stable release. It reports differences, installer conflicts and compatibility.

Checks and updates contact public GitHub endpoints anonymously. GitHub can see your IP address. Rigger sends no project data, instructions or credentials. If a check fails or hits a rate limit, keep the current copy and retry later. Development builds without a matching release cannot be verified automatically.

Weekly release notices are separate from [prompt reminders](install.md#optional-reminders). Release notices are off by default. With Unix `fcntl` locking, `$rigger notices on` checks during ordinary use at most once a week and shows a new release once. Network errors skip the notice. Nothing runs in the background. `$rigger notices off` removes the preference and cache in `~/.rigger/notices.json`.

## Replace Core

Back up the installed skill, installer record and private Rigger data. Read the [notes for your version](#version-notes). Use only the trusted installed updater. Never run a project-supplied copy.

**Can the updater handle this install?** You need Python 3.9 or newer and atomic directory exchange on macOS or Linux. Supported layouts include a clean manual folder named `rigger` or a canonical, unpinned GitHub install in `.agents/skills/rigger`. The CLI requires a v3 global lock (including XDG state) or v2 project lock.

If client copies share a lock, update them together through the installer. For forks, private repositories, pinned tags or unsupported layouts, [install a reviewed tag by hand](install.md#by-hand) with appropriate access. Restore both the package and installer record to undo a manual replacement.

1. Ask for `$rigger update`. Review the versions, files, notes and full commit ID. The preview installs nothing.
2. Use `$rigger update --apply <commit>` with that exact ID. If it changes, preview again. Local edits, unsupported sources or invalid downloads stop the update.
3. Restart your assistant. Compare `$rigger version` with the release and try your personal commands.

**Updating from 1.5.0 or earlier?** The older updater can’t offer [prompt reminders](install.md#optional-reminders). After restarting, use `$rigger setup` in Codex or `/rigger setup` in Claude Code or Cursor. You can also ask Rigger directly for a task that allows changes.

Starting with 1.5.1, the updater offers reminders after a successful Core update. Version checks, release checks, previews and failed updates skip the offer.

Review [what each connection reads](install.md#what-the-hooks-read) and the proposed changes to your client settings. If you already have the Codex hook in User config, [review the move to the Rigger plugin](#moving-from-160).

You can decline without changing that client’s settings. A reminder setup failure leaves the Core update intact. Call Rigger directly until you [verify the connection in a new chat](install.md#verify-each-connection).

Core checks GitHub’s release metadata, tag, archive revision, manifest and Git tree over HTTPS. This relies on GitHub and the repository. There is no independent publisher signature.

## Undo a Core update

Before returning to 1.7.0 or earlier, [pause standing assignments and their host schedules](#moving-from-170). Back up private records before switching.

Before returning to 1.6.0 or earlier, [disconnect Cursor and the Codex plugin and preserve unfinished work](#moving-from-160). For 1.5.1 or earlier, also [restore any guarded workflows](#moving-from-151). For 1.4.1 or earlier, [disconnect all remaining reminders](#moving-from-141). Keep workspace history intact. Pause incompatible tasks before switching.

Run `$rigger rollback` from the same installation. It works offline for the latest recorded switch, including an interruption before the installer record was saved. It refuses to overwrite later edits.

**If the installed command fails**, keep the private backup and transaction under `~/.rigger/updates/`. Find the recovery path printed before the switch. Run the private copy for this installation.

```sh
python3 -I -B "/path/shown/by/the/update/rollback.py"
```

Verify the restored version in a fresh session. If a lock remains, confirm no installer is running before using the skills CLI to resolve it. Never remove an active lock.

## Upgrade one factory

Use the project’s Git checkout. Apply and rollback require atomic file exchange on macOS or Linux.

1. Run `$rigger upgrade --preview`. Inspect the private diff for path repairs, the Core version and checkpoint and approval reminders. Confirm your specialist bindings, decisions and private data stay intact.
2. Resolve ambiguous bindings, missing catalogs, changed managed sections or a newer contract before proceeding.
3. Run `$rigger upgrade --apply <digest>` for the exact preview, or `$rigger upgrade` after review. Rigger verifies a private snapshot under the Git common directory in `rigger/upgrades/`. Review team changes locally.
4. Repeat the preview to confirm the factory is current.

To undo the latest change or recover an interruption, run `$rigger upgrade --rollback` in the same worktree. Later edits to affected files block restoration. Other work, including runs and decisions, survives. Core stays installed.

## Version notes

Start at your installed version and check each intervening release. Back up private state, including `~/.rigger/tasks/`, `~/.rigger/setup/`, `~/.rigger/workspaces/` and `~/.rigger/blueprints/`. Keep pinned selections and history intact. No factory migration is required for these Core updates.

### Moving from 1.7.0

Your client connections, activation mode and project safeguards stay in place. No factory migration is required. Try `$rigger assignments` for a preview or [check loose ends](../skills/rigger/references/intake.md#check-loose-ends). The update creates no schedule. On another machine, [install a clean copy](install.md#on-a-second-machine).

**Before rolling back**, pause the host schedule first. Then [pause each assignment and report routine](../skills/rigger/references/standing-assignments.md#before-rolling-back). Check any work already in progress. Preserve `~/.rigger/workspaces/`, `~/.rigger/briefings/` and `~/.rigger/intake/` with your private backup. Core 1.7.0 can’t resume standing assignments. Use `$rigger open-loops` there for unfinished requests.

After restoring a compatible Core, check the original receipts against what actually ran before resuming. Keep a single active schedule for each job.

### Moving from 1.6.0

These connection steps also apply if you’re updating directly from 1.5.1. Core 1.7.0 keeps your activation mode and any safeguards you enabled in 1.6.0.

**Already using the Codex hook?** Ask for `$rigger activation connect codex`. In the preview, check which entry Rigger proposes to remove from User config and which plugin it will install. Approve the move only if the old entry matches the original command from 1.5.1 or 1.6.0. If it differs or the install fails, check both User config and From Plugins before retrying. Keep only one Rigger prompt hook. [Review and trust the plugin hook](install.md#codex) yourself.

**Other clients.** Keep an existing Claude Code connection. [Connect Cursor](install.md#cursor) separately if you want a reminder when a Project chat starts. [Verify each connection](install.md#verify-each-connection) after the update.

**Before rolling back to 1.6.0 or earlier**, [disconnect Cursor](install.md#disconnect-a-client) first. Older helpers can’t handle Cursor events. Uninstall the Rigger plugin and remove only its entry from the personal marketplace. You can leave the source copy in `~/.codex/plugins/rigger/` or remove it after verifying that it’s unchanged. If you want the older Codex connection, review it after the rollback. Check for an existing hook before adding one. Keep a backup of `~/.rigger/activation/`.

Pause any [brain dump](../skills/rigger/references/intake.md) work and preserve `~/.rigger/intake/` with its task and workspace records. Older releases can’t reconcile those requests. After returning to a compatible version, use `$rigger reconcile` and check what actually started before resuming. Older versions ignore [recurring reviews](../skills/rigger/references/ways-of-working.md#choose-a-review). Use `$rigger reviews off` before rollback if you want them to stay off when you return.

### Moving from 1.5.1

Going straight to 1.7.0 or later? [Review your client connections](#moving-from-160), especially the move from User config to the Rigger plugin.

Core 1.6.0 keeps existing workflow checks advisory. To require proof before a step, [try the offline example](../examples/customer-claim/README.md) first. Pause affected queues and update every host and worker. Connect the reviewers and guard each protected action. [Preview the change](../skills/rigger/references/preconditions.md#migrate-and-roll-back) with the owner. Save the restore point. Older runs may need a new request and fresh reviews.

**Before returning to 1.5.1 or earlier**, pause protected work. Restore the earlier settings with Core 1.6.0 or later and keep a compatible copy to read protected history. Older versions cannot enforce the guard. Leave affected work paused until you verify equivalent protection. Then [undo the Core update](#undo-a-core-update).

### Moving from 1.5.0

Core 1.5.1 offers to connect each client separately. Existing reminders keep their settings. [Returning to 1.5.0](#undo-a-core-update) keeps the original Codex and Claude Code hooks and removes the automatic offer. Back up `~/.rigger/activation/` with your private state.

### Moving from 1.4.1

Core 1.5.0 uses [Conversation by default](install.md#activation). Ask for edits in the same chat without repeating Rigger’s name. The update installs no prompt hooks. Factory contract 2 stays current.

Before [rolling back to 1.4.1](#undo-a-core-update), [disconnect any reminders](install.md#optional-reminders) in each client. Otherwise the client may try to run a missing helper. Keep `~/.rigger/activation/` in your private backup. Core 1.4.1 ignores those settings.

If you’re returning to an older development build with activation support, undo `$rigger off` with `$rigger on` first. Use `/rigger on` in Claude Code.

### Moving from 1.4.0

[Preview the Core update](#replace-core) to 1.4.1. Content Team stays at 1.0.0. Its [Validated rating](content-team-trial.md) covers Rigger’s Markdown guides. No factory migration is needed.

[Rolling Core back](#undo-a-core-update) restores the Experimental rating in 1.4.0. For a manual replacement, [restore your backup](install.md#by-hand).

### Moving from 1.3.0

Core 1.4.0 preserves pinned Blueprints. You can [preview SaaS Startup](../skills/rigger/references/profiles.md) before saving a private profile. [Sharing a Blueprint](../skills/rigger/references/exchange.md) excludes personal choices.

Before returning to 1.3.0, pause tasks with activities or private profiles. Pause any workspace with a plugin skill override such as `kit:review`. Core 1.3.0 cannot open it, even without a Blueprint. Resume on 1.4.0 or later.

### Moving from 1.2.0

Core 1.3.0 keeps factory history and permissions. Review a [project brief](../skills/rigger/references/project-knowledge.md) with `$rigger advise` or `$rigger setup`. Approve each decision and its readers separately. Pause runs using project criteria or coordinated reviews before rollback. Older versions may skip checks.

### Moving from 1.1.0

[Consultations](../skills/rigger/references/coordination.md#consultation-shortcuts) need an assistant that can isolate reviewers for independent judgments. Advice alone saves nothing. Resume saved reviews with Core 1.2.0 or later.

### Moving from 1.0.0

Keep review records, overrides and restore points for Core 1.1.0 or later. To reverse a [workflow change](../skills/rigger/references/workflow-maintenance.md#approve-or-restore-a-change), preview and approve its restore separately.

### Moving from 0.5.0

An older local Blueprint may exclude Core 1.0. You can list or replace it. Ask for a tested revision before importing or using it. [Check compatibility](compatibility.md).

### Moving from 0.4.0

Returning to 0.4.0 pauses library work, retrospective receipts and runs on retired routes. Restore a compatible Core to continue.

### Moving from 0.3.0

Guided setup and Blueprints are optional. Version 0.3.0 cannot resume setup drafts or read workspaces with Blueprint history.

### Moving from 0.2.0

Use the [Core update steps](#replace-core). Version 0.2.0 cannot operate the newer task and workspace records. Restore compatible Core to resume.

### First update from 0.1.0

This version has no maintenance helper. Back up the full package and installer record. [Move personal edits outside Core](install.md#moving-existing-customizations).

Use `npx skills update rigger -g` globally or `npx skills update rigger -p` in the project. These follow the configured source, which may include unreleased changes. For an exact release, [copy the tag by hand](install.md#by-hand).

Restart, verify the version and test a personal command without acting externally. If needed, restore both backups. Core cannot roll back a switch it never recorded.
