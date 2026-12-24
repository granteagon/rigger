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

Choose your assistant if prompted. Open a fresh session.

## Check the installation

Ask **Codex** for `$rigger version` or **Claude Code** for `/rigger version`. The offline check reports the installed Core version and, when available, the selected factory format. For a copy from tag `v1.4.0`, expect Core 1.4.0.

If Rigger is missing, [check the client folder](#choose-a-client). Confirm that it contains the complete skill, including `SKILL.md`, `core.json`, `scripts/` and `references/`. Restart the session in the intended project and try again.

Ready? [Try the first example](../README.md#getting-started). A ticket key or URL starts work and can create a project workflow. For setup alone, ask for `$rigger setup only`.

## Choose a client

- [Codex](https://learn.chatgpt.com/docs/build-skills) looks for personal skills in `~/.agents/skills/`. Type `$` to select Rigger.
- [Claude Code](https://code.claude.com/docs/en/skills) uses `~/.claude/skills/`. Substitute `/rigger` for `$rigger` in examples.
- [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) and [Claude on the web](https://support.claude.com/en/articles/12512180-use-skills-in-claude) have separate skill settings. Where supported, upload the complete reviewed `skills/rigger` folder as a ZIP. Ask “Show me the [Solo Founder example](walkthrough.md#what-needs-my-attention). What needs my attention?” Confirm the bundled Python helper ran. If scripts or persistent files are unavailable, use a local client.

Local checkpoints, workspaces and maintenance need Python 3.9 or newer and a private home directory. Task and workspace files need owner-only permissions and hard links. Workspace writes also need Unix file locking through `fcntl`. Repository features require Git.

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
