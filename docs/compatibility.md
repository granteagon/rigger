# What survives a Rigger upgrade?

Updating Core replaces the installed skill. Your factories, notice settings, pinned starters and reader permissions stay unchanged. Core 1.8.0 supports factory contract 2 and Blueprint schema 1.

Check your installed version with `$rigger version`. Find the part you want to change below, then follow the [update or recovery steps](updates.md).

| Surface | Supported behavior in Core 1.x | If it does not match |
| --- | --- | --- |
| Core | A clean, stable 0.2.0 through 1.7.0 installation can preview a direct update to a newer stable release. Canonical GitHub installs use a global v3 or project v2 installer record. Clean manual copies are supported. | For 0.1.0 use [manual replacement](updates.md#first-update-from-010). Preserve edits and reconcile pinned, shared or ambiguous installs manually. |
| Standing assignments | Core 1.8.0 adds [local assignments and reports](../skills/rigger/references/standing-assignments.md). The host owns the schedule. | [Pause schedules and assignments](updates.md#moving-from-170) before returning to 1.7.0 or earlier. |
| Activation | Core 1.5.0 adds [chat and checkout controls](install.md#activation). Core 1.5.1 offers [per-client reminders](install.md#optional-reminders). Core 1.7.0 adds a Codex plugin and Cursor chat-start reminders. | [Disconnect new integrations before returning to 1.6.0 or earlier](updates.md#moving-from-160). [Disconnect all reminders before returning to 1.4.1 or earlier](updates.md#moving-from-141). |
| Brain dumps and reviews | Core 1.7.0 adds private drafts, follow-up views and optional recurring reviews. | [Preserve unfinished work](updates.md#moving-from-160) before rollback. Earlier releases ignore review preferences. |
| Factory | Contract 2 is current. Unversioned and contract 1 pointers with unambiguous private or team bindings can be previewed and migrated separately. | Leave newer contracts, missing catalogs and ambiguous paths untouched. Keep a complete backup. |
| Personal commands | The optional owner-controlled `~/.rigger/extensions.md` entry point remains outside Core. Personal commands precede ticket intake. Built-in maintenance and explicit owner permissions retain priority. | An unsafe or unreadable file stops routing. Fix its ownership or permissions before retrying. |
| Blueprints | Schema 1, contract 2, private visibility. Core must be at least the manifest minimum and strictly below its upper bound. The original 1.0.2 starters cover Core 0.4 through 1.x. The four team demonstrations require Core 1.1 or later. Content Team ships with Core 1.4 and works as an imported bundle on 1.3. SaaS Startup, task-specific activities and private profiles require Core 1.4 or later. | No silent range widening. List or replace incompatible library entries. Reject future schemas, contracts, downgrades and unresolved conflicts. |
| Blocking checks | [Preconditions](../skills/rigger/references/preconditions.md) are optional from Core 1.6.0. A protected step needs current reviews and an explicit request to produce. | [Restore earlier settings before returning to 1.5.1 or earlier](updates.md#moving-from-151). Keep a compatible reader for guarded history. |
| Tasks and workspaces | Existing task checkpoints and workspace runs keep their original selections. Reader context, conflicts and revoked decisions are checked again. | Core 1.3.0 cannot open a workspace with a plugin-qualified workflow override such as `kit:review`. Preserve newer state on rollback. Use the compatible Core before resuming library or retired workflow operations. |

## Deprecation policy

During 1.x, preserve these supported entry points and readable formats. Announce a planned removal in the changelog and the affected guide at least one minor release before removal. Include the replacement, migration preview, recovery instructions and last compatible version. Remove a supported interface only in a new major version. Reject unsafe input immediately and document any stricter validation. Never repoint a released tag. The compatibility promise covers the documented interfaces above. It does not guarantee the private JSON implementation, a particular agent response or continued availability of a third-party service.

## Reproduce the checks

Use a full Git clone with all fifteen stable tags through v1.7.0, Python 3.9 or newer, owner-only storage, hard links and atomic directory exchange. The commands use disposable homes. The first command tests **committed HEAD** in a new local clone. It rejects moved tags.

```sh
python3 -I -B tools/verify_compatibility.py
python3 -B -m unittest discover -s tests -v
```

The first command prints the commit and package tree. It uses local Git objects in place of release metadata and downloads.

- **0.1** keeps a complete copy for manual recovery.
- **0.2–1.7.0** switch real files and installer records. The candidate then rolls back offline.
- **0.3–1.7.0** also resume a task and save evidence. The trial checks that the evidence survives rollback.

| Additional behavior | Regression evidence |
| --- | --- |
| Assignment limits, private reports and requests for a decision | [Controls](../tests/test_assignment_controls.py), [briefings](../tests/test_briefing.py) and [owner input](../tests/test_owner_input.py) |
| Blocking and advisory checks, retries, handoffs and restoration | [Preconditions](../tests/test_preconditions.py) |
| Reminder choices, repeat offers, changed settings and update failures | [Prompt reminders](../tests/test_reminders.py) |
| Drafts, recovery and recurring reviews | [Intake](../tests/test_intake.py), [project health](../tests/test_check_in.py) and [review timing](../tests/test_review_cycle.py) |
| Chat controls, checkout settings and simulated client prompts | [Activation](../tests/test_activation.py) |
| Interrupted switch, later edits, independent offline recovery, global and project locks | [Core recovery](../tests/test_updates.py) |
| Private, team, legacy, customized and future-format pointers | [Factory upgrades](../tests/test_factory_upgrade.py) and [offline inspection](../tests/test_core.py) |
| Cross-repository checks and isolated tasks without Git | [Workspace journeys](../tests/test_workspace.py) and [ordinary tasks](../tests/test_tasks.py) |
| Contributor installation, offline use, pinning and restoration | [Contribution](../tests/test_contribute.py), [exchange](../tests/test_exchange.py) and [Blueprint upgrades](../tests/test_blueprint.py) |
| Task matching, saved choices, local edits, sharing and removal | [SaaS Startup](../tests/test_startup.py) and [Blueprint library](../tests/test_library.py) |
| Approved learning, unrelated readers, revocation and reversal | [Learning study](../examples/learning-study/README.md), [isolation](../tests/test_knowledge.py) and [retrospectives](../tests/test_retrospective.py) |

The automated checks cover local macOS installations. Linux, third-party clients, live release metadata, fresh public tag installs and real project upgrades remain separate verification targets. Record them against the exact candidate before claiming coverage. A failed or rate-limited lookup must leave the installed package intact. See [recovery](updates.md) and [release checks](releases.md).
