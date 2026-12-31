# Preparing a Rigger release

Use this checklist to prepare a Core release. To update an installed copy, follow [Updates and recovery](updates.md).

Check the Core version and factory contract in the [manifest](../skills/rigger/core.json). Change the contract number only when the on-disk format changes. Document legacy support, migration and recovery separately. Keep personal extensions outside the package.

## Version policy

Use `MAJOR.MINOR.PATCH`. Increment the patch for compatible fixes and the minor for compatible capabilities. Before 1.0, call out breaking changes in a new minor version. From 1.0 onward, incompatible changes to supported behavior require a new major version. Use a suffix such as `-dev.1` for development. Never move a published tag.

## Candidate checks

1. Select an exact commit. Review the changes to the complete skill directory for private material, undeclared dependencies and portability. Update the manifest and [changelog](../CHANGELOG.md) in the candidate. Document applicable factory formats, any explicit migration, recovery instructions and known limitations.
   Run `python3 -I -B skills/rigger/scripts/exchange.py audit`. Revisit Board evidence when Core changes the behavior of a starter.
2. From a clean checkout run `python3 -B -m unittest discover -s tests -v`. The tests install the package in disposable homes and use local Git fixtures. Exercise a fresh agent session with and without a personal command as a separate routing check.
3. Run the [compatibility matrix](compatibility.md) with all historical tags available. Record the package tree and any unverified environments. Run the following with the proposed stable tag. A development version must fail this check.

```sh
tag=v1.6.0
python3 - "$tag" <<'PY'
import json, re, sys
from pathlib import Path
version = json.loads(Path("skills/rigger/core.json").read_text())["version"]
if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version) or sys.argv[1] != "v" + version:
    sys.exit("The candidate and stable tag do not match")
PY
```

4. Record the tested commit and tag, the factory contract, and test results. Check that the default branch used by unpinned installs contains the intended package. A GitHub Release alone does not change what the installer serves.

## Publication and recovery

Get separate release authorization before tagging or publishing.

1. Tag the reviewed commit.
2. Publish a GitHub Release with the changes, compatibility, update and recovery steps, and [installation options](install.md#versions-and-update-notices).
3. Install a clean copy from the tag.
4. Make sure the reported version matches the tag.

Passing checks never authorize a push or release.

Before returning to 1.5.1, [pause guarded work and restore the previous settings](updates.md#moving-from-151). [Returning to 1.5.0](updates.md#moving-from-150) keeps connected reminders. Before returning to 1.4.1 or earlier, [disconnect optional reminders](updates.md#moving-from-141). To recover a previous Core, preserve the current installation and restore the backed-up package or a verified earlier tag. Confirm it understands the current factory contract before continuing. A Core rollback does not reverse a factory migration.
