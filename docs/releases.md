# Preparing a Rigger release

Use this checklist to prepare a Core release. To update an installed copy, follow [Updates and recovery](updates.md).

Check the Core version and factory contract in the [manifest](../skills/rigger/core.json). Change the contract number only when the on-disk format changes. Document legacy support, migration and recovery separately. Keep personal extensions outside the package.

## Version policy

Use `MAJOR.MINOR.PATCH`. Increment the patch for compatible fixes and the minor for compatible capabilities. Before 1.0, call out breaking changes in a new minor version. From 1.0 onward, incompatible changes to supported behavior require a new major version. Use a suffix such as `-dev.1` for development. Never move a published tag.

## Candidate checks

1. Select an exact commit. Review the changes to the complete skill directory for private material, undeclared dependencies and portability. Update the manifest and [changelog](../CHANGELOG.md) in the candidate. Document applicable factory formats, any explicit migration, recovery instructions and known limitations.
   Run `python3 -I -B skills/rigger/scripts/exchange.py audit`. Revisit Board evidence when Core changes the behavior of a starter.
2. From a clean checkout run `python3 -B -m unittest discover -s tests -v`. The tests install the package in disposable homes and use local Git fixtures. Exercise a fresh agent session with and without a personal command as a separate routing check.
3. Test [activation](install.md#optional-reminders) on a fresh personal install and updates from both 1.5.1 and 1.6.0. Start with the packaged `skills/rigger/` alone. Verify one branded Codex plugin hook after an approved move from User config, Claude Code skill loading and Cursor’s Project reminder in a new single-folder chat. Compare a direct review with the same unprefixed request and follow-up. Test a declined connection, a missing trust approval and [rollback](updates.md#undo-a-core-update).
4. Try the [second machine instructions](install.md#on-a-second-machine) in a clean account without a separate Product Owner skill. Check a manual report, a repeated start, owner approval and a paused assignment. Verify that installation creates no schedule. Test the update from 1.7.0 and recovery.
5. Run the [compatibility matrix](compatibility.md) on the proposed stable revision with all historical tags available. Record the package tree and any unverified environments. Replace the example tag below with the proposed stable tag. A development version must fail this check.

```sh
tag=v1.8.0
python3 - "$tag" <<'PY'
import json, re, sys
from pathlib import Path
version = json.loads(Path("skills/rigger/core.json").read_text())["version"]
if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version) or sys.argv[1] != "v" + version:
    sys.exit("The candidate and stable tag do not match")
PY
```

6. Record the tested commit and tag, the factory contract, and test results. Check that the default branch used by unpinned installs contains the intended package. A GitHub Release alone does not change what the installer serves.

## Publication and recovery

Get separate release authorization before tagging or publishing.

1. Tag the reviewed commit.
2. Publish a GitHub Release with the changes, compatibility, update and recovery steps, and [installation options](install.md#versions-and-update-notices).
3. Install clean copies from the tag and with the ordinary unpinned skills CLI command.
4. Make sure the reported version matches the tag.

Passing checks never authorize a push or release.

Before rolling back, check each limit that applies.

- **1.7.0 or earlier** — [Pause host schedules and standing assignments](updates.md#moving-from-170).
- **1.6.0 or earlier** — [Disconnect Cursor and the bundled Codex plugin, then preserve unfinished work](updates.md#moving-from-160).
- **1.5.1 or earlier** — [Pause guarded work and restore the previous settings](updates.md#moving-from-151).
- **1.4.1 or earlier** — [Disconnect remaining reminders](updates.md#moving-from-141).

Preserve the current installation and [restore the backed-up package](updates.md#undo-a-core-update) or a verified earlier tag. Confirm it understands the current factory contract before continuing. A Core rollback does not reverse a factory migration.
