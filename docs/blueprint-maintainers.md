# Review a Blueprint submission

Inspect the diff first. Reject symlinks, binaries, commands, extra files, private data or claims of automatic approval. Run the [validator](../CONTRIBUTING.md#start-from-a-working-example) from a trusted checkout against a separate copy of the submitted folder. Never run contributor code.

1. Reproduce the draft and challenge one boundary. Check naming conflicts, suitability, rights and notices with the owner. Pattern checks alone cannot establish these.
2. Convene the [Blueprint Review Board](../skills/rigger/references/blueprint-review.md#convene-a-review). Record its decision separately from the submission.
3. For adoption, move the three files together. Keep the installed name on updates, even if the factory ID differs. Preserve attribution and notices.

| File under `submissions/YOUR-ID/` | Installed location after maintainer review |
| --- | --- |
| `manifest.json` | `skills/rigger/blueprints/NAME.json` |
| `fixture.json` | `skills/rigger/fixtures/NAME.json` |
| `credit.json` | `skills/rigger/credits/NAME.json` |

Update the [starter list](../skills/rigger/references/starters.md) and [Pages catalog](../site/guide/blueprints.html). From the candidate root, run the checks below.

```sh
python3 -I -B skills/rigger/scripts/exchange.py audit
python3 -I -B skills/rigger/scripts/examples.py all
python3 -B -m unittest discover -s tests -v
```

In a disposable home, check discovery with `$rigger setup`, preview, opt-in and upgrade. A release makes a starter available. Each team decides whether to adopt it. Earlier runs stay pinned.

## Try a reviewed submission before a Core release

A team can preview a copy in its private library. From a trusted checkout, validate the three files first. Inspect the exact revision, attribution and permission to share. This example combines the files in memory and previews the library change. Substitute the reviewed folder for `submissions/library`. The combined exchange input must fit within 256 KiB.

```sh
python3 -I -B - submissions/library <<'PY' | python3 -I -B skills/rigger/scripts/exchange.py add
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("skills/rigger/scripts").resolve()))
from contribute import load

folder = Path(sys.argv[1])
print(json.dumps({name: load(folder / (name + ".json"))
                  for name in ("manifest", "fixture", "credit")}, ensure_ascii=False))
PY
```

For a newer version of an existing local copy, replace `add` with `update`. Review the diff and example. Follow [private Blueprint exchange](../skills/rigger/references/exchange.md#receive-preview-and-update) for separate decisions to save the library copy and use it in a workspace. Keep the preview private. A team can decline an upgrade and continue using its pinned version.
