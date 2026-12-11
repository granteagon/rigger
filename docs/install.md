# Installation

Install the builder once per user or in an individual project. The Click replay is independent of the agent client and needs only the checkout and its test tools.

## With the skills CLI

For a user installation across repositories, run

```sh
npx skills add granteagon/rigger --skill rigger -g
```

Select your skill-capable client if the installer prompts. Invocation syntax and skill discovery paths vary by client. For an installation specific to one repository, omit `-g` and run the command at its root. That places installer files in the project. Pick the user installation for a private setup on a team repository. This uses the third-party skills CLI. For its Node.js requirements and other supported clients, see the [CLI documentation](https://github.com/vercel-labs/skills). The skill itself is Markdown. You can also copy its complete folder directly.

## By hand

Clone Rigger in a separate directory. In your target repository, run the following with the path to that clone. The final command copies only when the destination does not already exist.

```sh
mkdir -p .agents/skills
test ! -e .agents/skills/rigger && cp -R /path/to/rigger/skills/rigger .agents/skills/
```

For an existing installation, compare the complete skill directory with the new version before updating. For another agent client, copy the complete folder into that client's documented skill-discovery directory.

If you installed the previous `code-factory-builder` version, rerun the install command above to add the renamed skill. Open a new agent session to use `$rigger`.

## Manage factories

Start a chat in the target checkout. The installed builder is reusable across projects. Factory definitions and memory belong to each project.

| Content | Private factory (default for new projects) | Team factory |
| --- | --- | --- |
| Delivery and specialist skills, catalog | Git common directory under `rigger/skills/` | Project skill directory, normally `.agents/skills/` |
| Approved specialist decisions | Searchable Markdown in private storage | Team-approved entries can live alongside the tracked specialist. Private decisions use a local file. |
| Raw feedback, run records and triage | Git common directory under `rigger/data/` | Same private location for new runs |
| Factory selection and version | Private `rigger/factory.json` | Same local pointer, recreated from team definitions on a new clone |

Use `git rev-parse --path-format=absolute --git-common-dir` to find the private directory. Linked worktrees of the same clone share it. Separate clones, including two checkouts with the same folder name elsewhere, have separate private state. Keep anything you need before deleting a clone. Inside another repository, run the same `$rigger` command. A new clone that contains team skills can discover them directly.

**Upgrade.** For a user installation managed by the skills CLI, run `npx skills update rigger -g` after a new release. For a manual installation, update the complete builder directory. Then invoke `$rigger upgrade` in each project you want to migrate. Existing tickets keep using their recorded factory and run folder. Upgrade an older factory before invoking its delivery or specialist skills directly to pick up the current approval rules. The upgrade preserves project-specific rules, approved decisions and older runs. It reports new bindings and any conflict that needs your decision.

**Share.** Use `$rigger setup only in team mode` to start with portable definitions, or `$rigger share` to prepare a private factory for team use later. Inspect the local changes, select any decisions suitable for the team, and use your normal review and commit process. Raw evidence stays local. After review, `$rigger use team mode` selects the team definitions. `$rigger use private mode` creates or reuses your private copy. Existing tracked files and Git history retain what was previously shared.

## Check the installation

Open a new project session and enter `$rigger ${your_ticket}`, replacing the placeholder with your ticket key or URL. The [getting-started walkthrough](../README.md#getting-started) also shows how to give Rigger work in plain language. Rigger creates a missing delivery factory and starts the ticket in that session. If you want just the workflow design, ask explicitly for a design.

| Symptom | What to check |
| --- | --- |
| The builder is missing | Confirm the session opened in the target repository and that the skill directory contains `SKILL.md` and the complete `references/` directory. Restart the project session after installation. |
| The agent begins working on a ticket during setup | Specify that the deliverable is the factory skill and run-folder contract. When ready, invoke the generated skill with the ticket, or pass it to the builder to route to an existing factory. |
| A gate is listed but never executes | Check its mechanism in the generated contract. Mark it instructional until a corresponding hook or required CI check is configured and tested. |

[Read the skill source](../skills/rigger/SKILL.md) · [Run the Click example](../examples/click/README.md)
