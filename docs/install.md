# Installation

Before installing, choose one job and a source you can check. For a component review, bring the ticket, a design frame and a screenshot. For a pricing review, bring the approved offer and a test checkout. An export works for a first run. Use an authorized connector or API when freshness matters. [How to connect sources](../skills/rigger/references/source-bindings.md)

## Choose a client

- **Codex** discovers personal skills in `~/.agents/skills/`. Select Rigger with `$` and try `$rigger version`. [Codex skill documentation](https://learn.chatgpt.com/docs/build-skills)
- **Claude Code** uses `~/.claude/skills/` for personal skills. Try `/rigger version`. Replace `$rigger` with `/rigger` in the examples. [Claude Code skills](https://code.claude.com/docs/en/skills)
- **ChatGPT and Claude on the web** have separate skill settings. Where supported, upload the complete reviewed `skills/rigger` folder as a ZIP using [ChatGPT Skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) or [Claude Skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude). Select Rigger and ask it to run the offline marketing example. Verify it ran the bundled Python helper. Use a local client if scripts or persistent files are unavailable.

## With the skills CLI

For a user installation across repositories, run

```sh
npx skills add granteagon/rigger --skill rigger -g
```

Select your skill-capable client if the installer prompts. Invocation syntax and skill discovery paths vary by client. For an installation specific to one repository, omit `-g` and run the command at its root. That places installer files in the project. Pick the user installation for a private setup on a team repository. This uses the third-party skills CLI. For its Node.js requirements and other supported clients, see the [CLI documentation](https://github.com/vercel-labs/skills). The skill uses Markdown instructions. Local checkpoints, workspaces and maintenance require Python 3.9 or newer and a private home directory. Ordinary task checkpoints and workspace records require owner-only files and a filesystem supporting hard links. Git is needed only for repository features. You can also copy its complete folder directly.

## By hand

Clone Rigger in a separate directory. In your target repository, run the following with the path to that clone. The final command copies only when the destination does not already exist.

```sh
mkdir -p .agents/skills
test ! -e .agents/skills/rigger && cp -R /path/to/rigger/skills/rigger .agents/skills/
```

From the same project root, check the copy you just installed:

```sh
python3 -I -B .agents/skills/rigger/scripts/inspect_core.py version
```

The first line shows `Rigger Core` followed by the installed version. Compare it with the version in `skills/rigger/core.json` in your source clone.

For an existing installation, compare the complete skill directory with the new version before updating. For another agent client, copy the complete folder into that client's documented skill-discovery directory.

If you installed the previous `code-factory-builder` version, rerun the install command above to add the renamed skill. Open a new agent session to use `$rigger`.

## Versions and update notices

From Core 0.2.0, use `$rigger check` for a read-only check and `$rigger update` to preview a stable release. Read the [update and rollback guide](updates.md) before replacing a package. The instructions below also cover earlier installations.

Ask for `$rigger version` in a fresh session. This reads the installed [Core manifest](../skills/rigger/core.json) and checks the current clone's recorded factory format offline. It creates no workflow. A missing pointer can also mean an older factory or a team definition awaiting selection. Outside Git, a private factory may be known only to the agent.

The Core version identifies the installed builder. A suffix such as `-dev.1` marks a development build. The factory contract describes the layout of project data. Several Core versions can support the same contract. Leave a newer contract intact until you have compatible Core instructions.

On [GitHub](https://github.com/granteagon/rigger), choose **Watch → Custom → Releases** for published release notifications. Check [changes](../CHANGELOG.md) for migration notes. For a global CLI installation, `npx skills check rigger -g` compares the recorded source with upstream. It can detect a development change before a release and can miss edits made directly to the installed files.

## Personal extensions

Keep personal routing and standards in one optional Markdown file outside the package. For example, a gardener can add this instruction to `~/.rigger/extensions.md` on their own machine.

> For `$rigger garden report`, use my plant journal reader to summarize observations and flag missing dates. If the reader is unavailable, report that and stop. Never activate equipment.

Create the directory and file yourself with owner-only permissions (on Unix, 700 and 600 respectively). Use regular files and directories. Rigger skips an absent file and rejects symbolic links and unsafe write permissions on Unix. Keep secrets in your credential manager. The agent reads these instructions across projects. Put project-specific decisions in the factory instead.

Version, sharing, mode selection, release checks, notices, Core updates, rollback and factory previews bypass personal commands. The agent consults the personal file for ordinary tasks and setup. When applying a factory upgrade, keep applicable personal standards and approval boundaries in force. Routing is instructional. The optional inspection helper reads text and never invokes a specialist. Rename the file to `extensions.disabled` and start a fresh session to disable it.

### Moving existing customizations

1. Back up your entire installed skill somewhere private, outside the installation and any repository. Compare it to the original Git revision. Review extra files and edited references as well as the entry point.
2. Move your own commands and standards to the personal file. Merge any existing personal instructions carefully. Update relative links for the new location. Keep specialist skills separate.
3. Install a Core build that supports extensions. In a fresh chat, check the version, one personal read-only command and one ordinary task in a disposable project. A personal command with a task identifier should stay in its own mode.
4. If verification fails, keep both copies, move the failed installation aside and restore the complete previous directory. Disable the new file while diagnosing the problem. No factory upgrade is needed for this change.

## Manage factories

Start a chat in the target checkout. The installed builder is reusable across projects. Factory definitions and memory belong to each project.

| Content | Private factory (default for new projects) | Team factory |
| --- | --- | --- |
| Delivery and specialist skills, catalog | Git common directory under `rigger/skills/` | Project skill directory, normally `.agents/skills/` |
| Approved specialist decisions | Searchable Markdown in private storage | Team-approved entries can live alongside the tracked specialist. Private decisions use a local file. |
| Raw feedback, run records and triage | Git common directory under `rigger/data/` | Same private location for new runs |
| Factory selection and version | Private `rigger/factory.json` | Same local pointer, recreated from team definitions on a new clone |

Use `git rev-parse --path-format=absolute --git-common-dir` to find the private directory. Linked worktrees of the same clone share it. Separate clones, including two checkouts with the same folder name elsewhere, have separate private state. Keep anything you need before deleting a clone. Inside another repository, run the same `$rigger` command. A new clone that contains team skills can discover them directly.

**Upgrade.** Back up the installed directory and compare local edits before moving from an earlier build. Follow the [update guide](updates.md). Updating Core leaves all factories alone. In a project, `$rigger upgrade --preview` shows a private diff and `$rigger upgrade` explicitly applies the compatible changes. The helper preserves project-specific rules, approved decisions and older runs. Resolve reported conflicts before continuing.

**Share.** Use `$rigger setup only in team mode` to start with portable definitions, or `$rigger share` to prepare a private factory for team use later. Inspect the local changes, select any decisions suitable for the team, and use your normal review and commit process. Raw evidence stays local. After review, `$rigger use team mode` selects the team definitions. `$rigger use private mode` creates or reuses your private copy. Existing tracked files and Git history retain what was previously shared.

## Check the installation

Open a new project session and enter `$rigger ${your_ticket}`, replacing the placeholder with your ticket key or URL. The [getting-started walkthrough](../README.md#getting-started) also shows how to give Rigger work in plain language. Rigger creates a missing delivery factory and starts the ticket in that session. If you want just the workflow design, ask explicitly for a design.

| Symptom | What to check |
| --- | --- |
| The builder is missing | Confirm the session opened in the target repository and that the skill directory contains `SKILL.md` and all packaged files including `core.json`, `scripts/` and `references/`. Restart the project session after installation. |
| The agent begins working on a ticket during setup | Specify that the deliverable is the factory skill and run-folder contract. When ready, invoke the generated skill with the ticket, or pass it to the builder to route to an existing factory. |
| A gate is listed but never executes | Check its mechanism in the generated contract. Mark it instructional until a corresponding hook or required CI check is configured and tested. |

[Read the skill source](../skills/rigger/SKILL.md) · [Run the Click example](../examples/click/README.md)
