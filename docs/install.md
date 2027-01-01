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

Send `$rigger version` in **Codex** or `/rigger version` in **Claude Code** or **Cursor**. The offline check reports the installed Core version and, when available, the selected factory format. For this release, expect Core 1.8.0.

If Rigger is missing, [check the client folder](#choose-a-client). Confirm that it contains the complete skill, including `SKILL.md`, `core.json`, `scripts/` and `references/`. Restart the session in the intended project and try again.

A version check skips setup. For automatic activation, [connect your client](#optional-reminders) and [verify the connection](#verify-each-connection).

Ready? [Try the first example](../README.md#getting-started). A ticket key or URL starts work and can create a project workflow. For setup alone, ask for `$rigger setup only`.

## On a second machine

Run the [same personal install command](#with-the-skills-cli) on the new machine. Check the version in a fresh chat. For local assignments and briefings, use Python 3.9 or newer and a private home directory on a POSIX system.

Try `$rigger assignments` in Codex or `/rigger assignments` in Claude Code or Cursor. You should see [what you can rehearse](../skills/rigger/references/standing-assignments.md#try-one-item) without starting a job. In a Git checkout, ask for “today’s priorities” with the Rigger prefix to save a private briefing. The separate Product Owner skill is optional.

The installer leaves your first machine’s assignments, approvals, reports and client settings there. [Connect each client](#optional-reminders) on the new machine if you want reminders. If a host already runs your reports, leave that schedule in one place. Two machines can run the same job twice.

## Choose a client

- [Codex](https://learn.chatgpt.com/docs/build-skills) looks for personal skills in `~/.agents/skills/`. Type `$` to select Rigger.
- [Claude Code](https://code.claude.com/docs/en/skills) uses `~/.claude/skills/`. Substitute `/rigger` for `$rigger` in examples.
- [Cursor](https://cursor.com/docs/skills) reads `~/.agents/skills/` and `~/.cursor/skills/`. Use `/rigger`. If you share the Codex copy, keep a single installation.
- [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) and [Claude on the web](https://support.claude.com/en/articles/12512180-use-skills-in-claude) have separate skill settings. Where supported, upload the complete reviewed `skills/rigger` folder as a ZIP. Ask “Show me the [Solo Founder example](walkthrough.md#what-needs-my-attention). What needs my attention?” Confirm the bundled Python helper ran. If scripts or persistent files are unavailable, use a local client.

Local checkpoints, workspaces and maintenance need Python 3.9 or newer and a private home directory. Task and workspace files need owner-only permissions and hard links. Workspace writes also need Unix file locking through `fcntl`. Repository features require Git.

## Activation

Start a task with `$rigger` in Codex. Use `/rigger` in Claude Code and Cursor. In **Conversation**, the recommended default, you can ask for changes in the same chat without repeating the prefix.

Send `$rigger activation` to see the current setting and where it applies. Use the slash prefix in Claude Code and Cursor. Send each command separately.

### Work directly with your assistant

- `$rigger skip` leaves the next request to your assistant. To skip Rigger in one message, start with `Do this without Rigger:` followed by your request.
- `$rigger pause` pauses Rigger in this chat. Look for **Rigger · Paused**.
- `$rigger resume` or “Resume Rigger” ends the pause or cancels a pending skip. Rigger should revisit any work you changed. Resuming grants no new permission.

### Choose a setting for this checkout

Saving this setting requires Python 3.9 or later and private local storage on a POSIX system. Your clients share the setting for that checkout. Linked Git worktrees have separate settings. Outside Git, the setting applies to the current folder.

- `$rigger activation project` includes relevant work even in new chats. For reminders in new chats, [connect and test each client separately](#optional-reminders). Until then, call Rigger directly.
- `$rigger activation conversation` returns to the default. Start with a direct request.
- `$rigger off` selects **Explicit**. Call Rigger each time. Resuming a chat leaves this setting alone.
- `$rigger on` restores the previous automatic setting, or Conversation if none was saved. It also clears this chat’s pause or skip.

In Conversation mode, `on` can restore an active task only in the chat where you used `off`. If the assignment is unclear, name it directly.

### Optional reminders

**Check your version first.** Core 1.7.0 and later include the Codex plugin and Cursor connection. Keep existing 1.7.0 connections when you update. Already using a Codex hook from 1.5.1 or 1.6.0? [Review the move to the plugin](updates.md#moving-from-160) before adding a hook.

Use a trusted personal install on a POSIX system with Python 3.9 or later. Keep client settings outside repositories. A project-only install leaves account settings alone. You can always call Rigger directly.

Start a fresh chat and ask for `$rigger setup` or `/rigger setup`. Rigger can also offer connections on your first direct task that allows changes or [after an update](updates.md#replace-core). Read-only checks, shared sessions, pauses and skips bypass the offer.

Review [what each hook reads](#what-the-hooks-read), the command and the files it changes. **Connect** approves that client alone. **Not now** skips this version. **Don’t ask again** survives updates. You can still request a preview with the commands below.

#### Codex

Ask for `$rigger activation connect codex`. Automatic setup needs the Codex CLI and Python 3.9 or newer at `/usr/bin/python3`. Review the proposed files and installation command before you approve.

Rigger copies its bundled plugin to `~/.codex/plugins/rigger/` by default, registers that copy in `~/.agents/plugins/marketplace.json` and asks the CLI to install it. If you use a custom `CODEX_HOME`, check the destination in the preview. Leave an existing plugin in place until you’ve checked it.

Open **Settings → Hooks → From Plugins → Rigger** or use `/hooks` in the CLI. [Review the hook](https://developers.openai.com/codex/hooks/) that ends in `hook codex`. Trust just that command if you approve it. If you see two Rigger entries, stop and [check the older connection](updates.md#moving-from-160).

#### Claude Code

Ask for `/rigger activation connect claude`. Review the proposed `UserPromptSubmit` command in `~/.claude/settings.json`. On relevant work the reminder directs Claude Code to load Rigger with its Skill tool.

#### Cursor

Open Cursor once so it creates its settings folder. Ask for `/rigger activation connect cursor`. Review the `sessionStart` command in `~/.cursor/hooks.json`. For automatic activation, select **Project** and open a new local chat with one project folder. Background agents and workspaces with multiple roots get no reminder.

#### What the hooks read

Codex and Claude Code run a local hook on submitted prompts across projects. Rigger stores settings and hashed identifiers in `~/.rigger/activation/` without saving prompt text. Cursor checks the project setting at [chat start](https://cursor.com/docs/agent/hooks) only. Its hook reads no prompts or transcripts. [Weekly release notices](updates.md#check-without-installing) are separate.

#### Verify each connection

Restart the client if needed. Check your [current mode](#activation) first. Switching modes affects all your clients in this checkout and clears previous chat markers.

First check that the reminder arrives. Choose **Project** with `$rigger activation project` in Codex or `/rigger activation project` in Claude Code or Cursor. Open a fresh chat there.

- **Codex** — Send `$rigger activation probe`.
- **Claude Code** — Send `/rigger activation probe`.
- **Cursor** — Ask “Rigger activation probe” and check for the Project reminder from the start of this chat.

Look for confirmation that the client delivered the reminder. If it’s missing, check the selected folder, mode and hook trust before retrying. Use direct calls while you investigate. Adding another hook can deliver the same prompt twice.

Open another chat in the same project. Try this without the prefix.

> Review our editor for handoff. Save must be visible on desktop and mobile. The desktop screenshot shows Save. We have no mobile screenshot or test. What can we sign off? Use only these facts. Make no changes.

Look for **Rigger** in the review. Desktop visibility is confirmed. Mobile should stay unverified. Reply “Now a mobile screenshot shows Save clipped off-screen.” Mobile should change to a failure. Compare with the same request prefixed by `$rigger` or `/rigger` in another fresh chat. Keep Project for automatic activation. If you switched only for this test, [restore your previous setting](#choose-a-setting-for-this-checkout).

#### Disconnect a client

Ask for `$rigger activation disconnect codex`, `/rigger activation disconnect claude` or `/rigger activation disconnect cursor`. Review the removal before approving it. Keep the same mode for the [fresh chat probe](#verify-each-connection) and expect no reminder. [See what the helper stores](../skills/rigger/references/activation.md#connect-a-client).

## By hand

Clone Rigger separately. Check out the [release tag](https://github.com/granteagon/rigger/releases) you want. If you’re replacing a manual copy, back up the complete package, installer record (if present) and private data. Move the old folder outside the assistant’s skill directories. Keep it until you’ve verified the replacement. If verification fails, move the new folder aside and restore both the old package and its matching installer record.

For a project install, run these commands in the target project. For a personal install in `~/.agents/skills/`, run them from your home directory instead. Replace `/path/to/rigger` with the clone location.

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
