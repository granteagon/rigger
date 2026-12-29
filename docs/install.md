# Install Rigger

Install the skill once for yourself or add it to a single project. A version check tells you which version your assistant loaded without starting a job.

Already installed? [Update or roll back Rigger](updates.md). For a manual copy, [install by hand](#by-hand).

## With the skills CLI

You need [Node.js and npx](https://github.com/vercel-labs/skills). Choose where to install **before** you run the command.

- **Personal** — Keep `-g` to use Rigger across projects without adding files to a shared repository.
- **One project** — Omit `-g` and run the command at the repository root. The installer adds files there.

```sh
npx skills add granteagon/rigger --skill rigger -g
```

Choose your assistant if prompted. The installer copies the skill files. It leaves your client’s prompt settings alone. Open a fresh session.

## Check the installation

Ask **Codex** for `$rigger version` or **Claude Code** for `/rigger version`. The offline check reports the installed Core version and, when available, the selected factory format. For a copy from tag `v1.5.0`, expect Core 1.5.0.

If Rigger is missing, [check the client folder](#choose-a-client). Confirm that it contains the complete skill, including `SKILL.md`, `core.json`, `scripts/` and `references/`. Restart the session in the intended project and try again.

**Coming after Core 1.5.0** — On a personal install, Rigger will offer [optional prompt reminders](#optional-reminders) during setup or your first direct Rigger task that allows changes. The version check skips this step.

Ready? [Try the first example](../README.md#getting-started). A ticket key or URL starts work and can create a project workflow. For setup alone, ask for `$rigger setup only`.

## Choose a client

- [Codex](https://learn.chatgpt.com/docs/build-skills) looks for personal skills in `~/.agents/skills/`. Type `$` to select Rigger.
- [Claude Code](https://code.claude.com/docs/en/skills) uses `~/.claude/skills/`. Substitute `/rigger` for `$rigger` in examples.
- [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) and [Claude on the web](https://support.claude.com/en/articles/12512180-use-skills-in-claude) have separate skill settings. Where supported, upload the complete reviewed `skills/rigger` folder as a ZIP. Ask “Show me the [Solo Founder example](walkthrough.md#what-needs-my-attention). What needs my attention?” Confirm the bundled Python helper ran. If scripts or persistent files are unavailable, use a local client.

Local checkpoints, workspaces and maintenance need Python 3.9 or newer and a private home directory. Task and workspace files need owner-only permissions and hard links. Workspace writes also need Unix file locking through `fcntl`. Repository features require Git.

## Activation

With Core 1.5 or later, start a task with `$rigger` in Codex or `/rigger` in Claude Code. In **Conversation**, the recommended default, you can ask for changes in the same chat without repeating the prefix.

Send `$rigger activation` to see the current setting and where it applies. In Claude Code, use `/rigger` instead of `$rigger` throughout. Send each command separately.

### Work directly with your assistant

- `$rigger skip` leaves the next request to your assistant. To skip Rigger in one message, start with `Do this without Rigger:` followed by your request.
- `$rigger pause` pauses Rigger in this chat. Look for **Rigger · Paused**.
- `$rigger resume` or “Resume Rigger” ends the pause or cancels a pending skip. Rigger should revisit any work you changed. Resuming grants no new permission.

### Choose a setting for this checkout

Saving this setting requires Python 3.9 or later and private local storage on a POSIX system. It applies to you in both clients. Linked Git worktrees have separate settings. Outside Git, the setting applies to the current folder.

- `$rigger activation project` includes relevant work even in new chats. For reminders in new chats, [connect and test each client separately](#optional-reminders). Until then, call Rigger directly.
- `$rigger activation conversation` returns to the default. Start with a direct request.
- `$rigger off` selects **Explicit**. Call Rigger each time. Resuming a chat leaves this setting alone.
- `$rigger on` restores the previous automatic setting, or Conversation if none was saved. It also clears this chat’s pause or skip.

In Conversation mode, `on` can restore an active task only in the chat where you used `off`. If the assignment is unclear, name it directly.

### Optional reminders

A local hook reminds your assistant when to use Rigger. It reads prompts across projects on this device. Rigger saves settings and hashed identifiers in `~/.rigger/activation/` without saving prompt text. [Weekly release notices](updates.md#check-without-installing) are separate.

Use a trusted personal installation on a POSIX system with Python 3.9 or later. Both clients can link to the same personal copy. For automatic offers, keep trusted personal settings outside repositories. A project-only install won’t offer to change account settings. Custom client directories may need manual review.

**Coming after Core 1.5.0** — In a fresh session, use `$rigger setup` in Codex or `/rigger setup` in Claude Code. You can also ask Rigger directly for a task that allows changes. Rigger will offer reminders on first use or after a [successful Core update](updates.md#replace-core).

Rigger skips the offer during read-only checks and shared sessions, while paused, or when you ask to skip Rigger. Clients that already have a reminder won’t get a duplicate.

Review the exact file and command for each client with a matching personal installation. You can choose **Connect** for Codex and **Not now** for Claude Code.

- **Connect** approves the change for that client only.
- **Not now** skips the offer for the rest of this version.
- **Don’t ask again** keeps that choice across updates until you connect the client manually.

Declining leaves that client’s settings alone.

**On Core 1.5.0 or to connect later**, preview `$rigger activation connect codex` or `/rigger activation connect claude`. Review the file and command before you approve the change.

#### Verify each connection

Review any trust request yourself. In Codex, check the command in `/hooks`. Restart the client if needed.

The setup helper can confirm the hook is configured. To see whether the client ran it, open a new chat there.

- In Codex, send `$rigger activation probe`.
- In Claude Code, send `/rigger activation probe`.

Look for a reminder from that client. If setup fails or the probe finds no reminder, call Rigger directly. Review the existing settings before retrying. Even a successful probe can’t guarantee how the assistant responds.

To remove the hook, use `$rigger activation disconnect codex` or `/rigger activation disconnect claude`. Review the removal before approval. Repeat the probe in a new chat and expect no reminder. [See what the helper stores](../skills/rigger/references/activation.md#connect-a-client).

## By hand

Clone Rigger separately. Check out the [release tag](https://github.com/granteagon/rigger/releases) you want. If you’re replacing a manual copy, back up the complete package, installer record (if present) and private data. Move the old folder outside the assistant’s skill directories. Keep it until you’ve verified the replacement. If verification fails, move the new folder aside and restore both the old package and its matching installer record.

For a project install, run these commands in the target project after replacing `/path/to/rigger` with the clone location.

```sh
mkdir -p .agents/skills
test ! -e .agents/skills/rigger && cp -R /path/to/rigger/skills/rigger .agents/skills/
```

An existing folder stops the copy. Check the destination before trying again. For another client, copy the complete folder to its skill directory. If you used `code-factory-builder`, reinstall under the new name. [Check the installation](#check-the-installation) in a fresh session.

## Versions and update notices

The [Core version](../skills/rigger/core.json) identifies the installed skill. A suffix like `-dev.1` marks a development build. The factory contract describes the project’s data format. If the format is newer than Core supports, leave the data intact and get a compatible version. A missing pointer can mean a legacy or unselected team factory.

From Core 0.2.0, `$rigger check` checks the release and `$rigger update` previews changes. [Review migration notes](../CHANGELOG.md) or choose **Watch → Custom → Releases** on [GitHub](https://github.com/granteagon/rigger). For a global CLI install, `npx skills check rigger -g` compares the recorded source with upstream. It can pick up unreleased changes and miss local edits.

## Personal extensions

Save personal instructions in `~/.rigger/extensions.md` outside the package. For example, a gardener might write this rule.

> For `$rigger garden report`, use my plant journal reader to summarize observations and flag missing dates. If the reader is unavailable, report that and stop. Never activate equipment.

Use a regular directory and file with owner-only permissions (Unix 700 and 600). Rigger skips a missing file and rejects symbolic links and unsafe Unix write permissions. Keep secrets in a credential manager.

Personal commands apply across projects during ordinary work and setup. The inspection helper only reads text. Version, sharing, mode selection, release checks, notices, updates, rollback and factory previews bypass those commands. Keep personal standards and approvals in force during factory upgrades. To disable extensions, rename the file to `extensions.disabled` and restart.

### Moving existing customizations

1. Back up the installed directory privately outside any repository. Compare all files with the original revision.
2. Merge your commands into the personal file. Fix relative links. Keep specialist skills separate.
3. Install a compatible Core. Check the version, a read-only personal command containing a ticket ID and an ordinary task in a disposable project. The personal command should stay in its own mode.
4. If a check fails, keep both copies. Move the failed installation aside, restore the previous directory and disable the new file while investigating.

## Manage factories

Each project keeps its own factory definitions and decisions. A listed check is instructional until its hook or CI check runs and passes a test.

- **Private by default.** Run `git rev-parse --path-format=absolute --git-common-dir`. Under that directory, `rigger/skills/` holds project skills and `rigger/factory.json` records the selection. Raw feedback, runs and triage stay in `rigger/data/`. Linked worktrees share this state. Back it up before deleting a clone.
- **Share with a team.** Use `$rigger setup only in team mode` or prepare an existing factory with `$rigger share`. Review the local changes and approve each shared decision before committing. New clones can discover tracked definitions, usually in `.agents/skills/`. Private decisions and raw evidence stay local.
- **Switch modes.** Use `$rigger use team mode` or `$rigger use private mode`. Switching leaves previous commits and tracked files intact.

[Upgrade one factory](updates.md#upgrade-one-factory) · [Read the skill](../skills/rigger/SKILL.md) · [Run the Click example](../examples/click/README.md)
