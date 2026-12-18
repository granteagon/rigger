# Preparing a Rigger release

The installed [manifest](../skills/rigger/core.json) is the source for the Core version and current factory contract. Keep the contract number unchanged unless the on-disk format changes. Document readable legacy versions, migration and recovery separately. Personal extensions live outside the package.

## Version policy

Use `MAJOR.MINOR.PATCH`. Increment the patch for compatible fixes and the minor for compatible capabilities. Before 1.0, call out breaking changes in a new minor version. From 1.0 onward, incompatible changes to supported behavior require a new major version. Use a suffix such as `-dev.1` for development. Never move a published tag.

## Candidate checks

1. Select an exact commit. Review the changes to the complete skill directory for private material, undeclared dependencies and portability. Update the manifest and [changelog](../CHANGELOG.md) in the candidate. Document applicable factory formats, any explicit migration, recovery instructions and known limitations.
2. From a clean checkout run `python3 -B -m unittest discover -s tests -v`. The tests install the package in disposable homes and use local Git fixtures. Exercise a fresh agent session with and without a personal command as a separate routing check.
3. Run the [compatibility matrix](compatibility.md) with all historical tags available. Record the package tree and any unverified environments. Run the following with the proposed stable tag. A development version must fail this check.

```sh
tag=v1.1.0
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

Only with separate release authorization, tag the reviewed commit and publish a GitHub Release. Include the change summary, compatibility, update and recovery instructions and a link to [subscriptions and installation](install.md#versions-and-update-notices). Verify that a clean copy from the tag reports the same version. Never infer permission to push a branch or publish from a passing check.

To recover a previous Core, preserve the current installation and restore the backed-up package or a verified earlier tag. Confirm it understands the current factory contract before continuing. A Core rollback does not reverse a factory migration.
