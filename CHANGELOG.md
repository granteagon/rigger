# Rigger changes

## 1.8.0 (2027-01-01)

- [Rehearse a standing assignment](skills/rigger/references/standing-assignments.md) before approving it. Inspect a start, pause new starts or retry the same item after an interruption.
- Ask `$rigger priorities` for a private project briefing or [`$rigger loose-ends`](skills/rigger/references/intake.md#check-loose-ends) for unfinished work. Reports run on request. Recurring reports need an approved schedule on the host.
- [Before asking you to decide](skills/rigger/SKILL.md#before-asking-the-owner), Rigger checks prior answers and available evidence. Work that needs your approval still waits.
- [Install on another machine](docs/install.md#on-a-second-machine) with the usual command. Private records stay on the original machine. Factory contract 2 stays current. No migration is required. [Pause scheduled work before rollback](docs/updates.md#moving-from-170).

## 1.7.0 (2026-12-31)

- [Connect Rigger](docs/install.md#optional-reminders) separately in each client. Codex gets a named Rigger plugin. Claude Code can load Rigger through its Skill tool. Cursor can remind you at the start of a chat in Project mode.
- Using the Codex hook from 1.5.1 or 1.6.0? [Review the proposed move](docs/updates.md#moving-from-160), trust the Rigger plugin hook yourself and [test it in a new chat](docs/install.md#verify-each-connection). Conversation stays the default.
- Send several requests together or use [`$rigger brain-dump`](skills/rigger/references/intake.md). Add `--capture-only` to save a private draft without starting work. Find drafts in `$rigger inbox`, check unfinished work with `$rigger open-loops` and spot conflicts with `$rigger reconcile`.
- Ask [`$rigger check-in`](skills/rigger/references/ways-of-working.md) what’s stuck. Ask `$rigger ways-of-working` for feedback on how you work together. If you enable weekly, monthly or quarterly reviews, Rigger checks for a due review at the end of ordinary work.
- Factory contract 2 stays current. No factory migration is needed. [Check rollback limits](docs/updates.md#undo-a-core-update) before switching back.

## 1.6.0 (2026-12-31)

- [Require current evidence](skills/rigger/references/preconditions.md) before assigning work and again when a worker runs it. Missing or expired reviews hold the affected item. [Try the offline example](examples/customer-claim/README.md) to see why the MCP roundup stops while a webhook lesson can proceed.
- Existing checks stay advisory by default. Connect your host to cover direct requests, scheduled jobs and delegated work. `READY` grants no permission to spend or publish.
- Factory contract 2 stays current. No factory migration is required. If you enabled the guard, pause affected queues and [restore the previous workflow settings](docs/updates.md#moving-from-151) before returning to 1.5.1.

## 1.5.1 (2026-12-29)

- [Choose prompt reminders](docs/install.md#optional-reminders) separately for Codex and Claude Code. Connect now, skip this version or decline future offers.
- Updating from 1.5.0? Restart and run setup or ask Rigger directly to make a change. [Rolling back to 1.5.0](docs/updates.md#moving-from-150) keeps existing connections. No factory migration is needed.

## 1.5.0 (2026-12-29)

- [Choose when Rigger joins in](docs/install.md#activation). By default, call Rigger once for a task and ask for edits in the same chat. Choose Project to include relevant work in new chats or Explicit to call Rigger each time.
- Skip one request or pause this chat. Use `$rigger off` and `$rigger on` for the whole checkout. In Claude Code, use `/rigger`.
- No factory migration is needed. Contract 2 stays current. Client reminders are optional. Disconnect them before [returning to 1.4.1](docs/updates.md#moving-from-141).

## 1.4.1 (2026-12-24)

- The [manual installation guide](docs/install.md#by-hand) now explains how to replace an existing copy and restore it if verification fails. Contributors can [run the working example](CONTRIBUTING.md#start-from-a-working-example), then break it and fix it before opening a pull request.
- Content Team 1.0.0 earned **Verified by Rigger** at the **Validated** level for Rigger’s Markdown guides. In [the trial](docs/content-team-trial.md), we restored an installation with a local file intact. The readers were AI simulations. Human comprehension and use on another project remain untested.
- No migration from 1.4.0 is required. Factory contract 2, Blueprint schema 1 and pinned versions stay unchanged. [Rolling back to 1.4.0](docs/updates.md#moving-from-140) restores the earlier Experimental rating.

## 1.4.0 (2026-12-24)

- Check the [Blueprint Review Board’s decisions](skills/rigger/references/blueprint-review.md) before choosing a starter. All 15 have version-specific reviews. Content Team and Social Media Team are Experimental. The other 13 are Examples. None has earned verification yet.
- Sample checks now reject negative counts. The campaign example also blocks a held metric in a draft or handoff, even if capitalization or spacing changes.
- [Try Content Team](skills/rigger/references/starters.md#content-team) before you publish a page. See why “Book instantly” misleads a reader when staff still have to confirm the request. Review the draft with Content and Design before deciding what to publish.
- Ask Rigger to find a Blueprint for a video ad. [Browse the library](skills/rigger/references/exchange.md), try an example, install a local copy and adjust its checks. Review a portable copy before sharing it. Uninstalling leaves existing workspaces and their history intact.
- [Start a SaaS project](skills/rigger/references/profiles.md) with a brief. Choose which skills to reuse for each task. Rigger checks those choices against the next project's available skills. Personal choices stay out of shared copies.
- No migration is required from 1.3.0. Factory contract 2 and Blueprint schema 1 remain current. Existing workspaces keep their pinned Blueprints. Task-specific activities and private profiles require Core 1.4.0. Before [rolling back](docs/updates.md#moving-from-130), pause those tasks and any workspace with a plugin skill override such as `kit:review`. Resume with Core 1.4.0 or later.

## 1.3.0 (2026-12-21)

- Start with `$rigger advise` or `$rigger setup` for a new or existing project. Review [project knowledge](skills/rigger/references/project-knowledge.md) from sources you authorize. You approve each standing rule and its readers. Advice saves nothing.
- [Coordinate specialists](skills/rigger/references/coordination.md) and check each deliverable. See which open drafts need another review when a rule changes.
- Factory contract 2 and Blueprint schema 1 stay current. No migration is required. Existing factory upgrades are optional. After rollback, [keep newer runs for a compatible Core](docs/updates.md#moving-from-120).

## 1.2.0 (2026-12-21)

- [Ask for a decision](skills/rigger/references/participation.md) without picking the team. Rigger selects qualified specialists and flags any checks it couldn’t cover.
- [Ask for independent judgments](skills/rigger/references/coordination.md#consultation-shortcuts) with `$rigger consensus`. Try `$rigger board` for an investment decision or `$rigger leadership` to check a deadline. All three stop at advice.
- [Preview a setup](skills/rigger/references/advisor.md) based on what you want to finish first and what your project already has.
- [Resume a recorded review](skills/rigger/references/coordination.md#continue-a-recorded-review) after an interruption. Recording requires your explicit approval.
- Factory contract 2 and Blueprint schema 1 stay current. No factory migration or new permissions are required.

## 1.1.0 (2026-12-18)

- [Trace a draft](skills/rigger/references/workspaces.md#inspect-rigger) to the writer and voice decisions its reviewer recorded. See what changed since that run. A host can limit the report to one workflow.
- [Test a correction](skills/rigger/references/workflow-maintenance.md) on the original case, a fresh case and a control. Owners can preview the impact, approve one change and restore it if a later draft gets worse.
- [Try four offline team examples](skills/rigger/references/starters.md) with invented data. Investigate a disputed charge, review a launch campaign, catch an API change that breaks a client or reconcile a simulated trading desk. Each example leaves a decision with a person.
- [Review a practice for reuse](skills/rigger/references/curation.md). Check the evidence and counterexamples privately. Test an invented example in a clean workspace before you approve an export.
- Factory contract 2 and Blueprint schema 1 stay current. No factory migration is required. [Check recovery limits](docs/updates.md#moving-from-100) before you use new workflow settings.

## 1.0.0 (2026-12-17)

- [Check compatibility](docs/compatibility.md) and reproduce direct upgrades from earlier packages. Factory contract 2 and Blueprint schema 1 stay current.
- Bundled starter revision 1.0.2 adds Core 1.x compatibility. Previously selected workflows remain pinned.
- [Explore seven illustrated workflows](examples/workflows/README.md) or try the offline garden example from the [quick start](README.md#getting-started).

## 0.5.0 (2026-12-17)

- [Review and export a Blueprint](skills/rigger/references/exchange.md) without moving workspace history or local access. Add and update private library entries independently of active runs.
- [Replay the feedback study](examples/learning-study/README.md) across seven fresh sessions, including an unrelated task and a revoked rule.
- [Compare repeated practices](skills/rigger/references/retrospectives.md) before changing a workspace. Review the impact, decline a recurring recommendation or undo an approved change.
- Starter updates extend compatibility through Core 0.5. Existing selections stay pinned.

## 0.4.0 (2026-12-17)

- Start with one task or opt into guided setup with private drafts, fresh previews and explicit confirmation.
- Try nine offline workflows, including a sensor-informed garden, and combine them into Solo Founder or independent print shop setups.
- [Contribute a Blueprint](CONTRIBUTING.md) with a synthetic example and a local validator.
- Keep factory contract 2. See [compatibility and rollback](docs/updates.md#moving-from-030) for workspaces using Blueprints.
- Validate and combine private workflow Blueprints, preview missing capabilities and sources, and preserve local changes across upgrades.

## 0.3.0 (2026-12-17)

- Start a private task from an export or guide. Resume by ID, review drafts and preserve proposed lessons without a repository. Existing project tickets keep their delivery workflow.
- Bind sources to questions and check the freshness of observations or revisions. Record gaps alongside usable evidence and keep permission to act separate.
- Coordinate [independent factories](skills/rigger/references/workspaces.md) across zero, one or many repositories. Preview adoption and keep the original runs in place.
- Use `$rigger structure` to see ownership, optional disciplines and explicit handoffs. Reference one specialist from multiple workflows.
- [Recall approved decisions](skills/rigger/references/shared-knowledge.md) by audience and find earlier drafts affected by a change or revocation. Repository contract 2 remains current. No migration is required.

## 0.2.0 (2026-12-17)

- Check the latest stable release, verify installed files and opt into a weekly reminder with `$rigger notices on`. Checks never install updates.
- Preview a Core update and apply the reviewed GitHub commit. Recover the previous package and installer record offline with `$rigger rollback`.
- Preview a selected factory upgrade, migrate supported legacy pointers and undo the change separately with `$rigger upgrade --rollback`. Contract 2 remains current.
- See the [upgrade guide](docs/updates.md) for the first update from 0.1.0, platform support and recovery.

## 0.1.0 (2026-12-16)

- Ask for `$rigger version` to see the installed Core version and the factory format it understands. The check works offline and leaves active work alone.
- Personal commands and standards can live in a private file outside the installed package. See [installation and migration](docs/install.md#personal-extensions).
- Factory contract 2 remains current. No factory migration is required. Existing unversioned installations need a manual comparison before replacement, especially if the installed skill contains custom instructions.
- Subscribe through **Watch → Custom → Releases** on GitHub. Automatic updates and in-session update notices are still planned.

## Earlier builds

Identify earlier installations by Git revision. The builder already supported private and team workflows, specialist memory, reference sources and explicit factory upgrades.
