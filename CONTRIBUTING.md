# Contribute a Blueprint

Anyone can open a pull request. Start with a workflow you know. A lending library, a neighborhood cleanup or a rehearsal schedule is welcome. You only need a checkout and Python 3.9 or newer to try the process offline.

## Decide what another team can reuse

Pick one job and the decision that ends it. Describe the roles, inputs and observable results. Keep account details, local skill bindings, reader feedback and run history private. Each team supplies its own sources and chooses its own skills.

For example, a content team might ask a reader to predict what a button opens. Record the prediction and the actual result. If the button promises a reservation but opens a request form, hold the draft. An offline example can count open findings. A person still has to read the page and follow the button.

## What evidence should I bring?

A new contributor can start with an **Example**. Show an invented input, the expected draft and a failure the workflow catches. Compare the decision with doing the job by hand. For instance, would both methods hold a notice at six days overdue? Say when a comparison or independent review is still missing.

The [Blueprint Review Board](skills/rigger/references/blueprint-review.md) assesses each version. **Experimental** adds a real workflow and independent review. **Validated** adds successful use, a comparison, a refinement and a successful rerun. **Proven** adds independent success on another project. Only those last two earn **Verified by Rigger**. **Deprecated** explains why to retire a workflow and how to move on.

Use the pull request description to request assessment or reassessment. Include the problem, intended user, independent domain review, limitations and links to evidence you can share. For a field trial, summarize the version, usual outcome, observed result, change and rerun. Keep raw material private. To challenge an existing level without changing files, open an issue with the version and a safe reproduction. Leave the rating to maintainers.

## Start from a working example

From the repository root, copy the [three-file template](examples/blueprint-template) to a new folder. When reviewing a contribution, run the validator from a trusted checkout and point it at the submitted folder.

```sh
mkdir -p submissions
cp -R examples/blueprint-template submissions/library
python3 -I -B skills/rigger/scripts/contribute.py submissions/library
```

The library example selects Book A at seven days overdue, holds Book B at six, then explains the hold after a simulated approval. No notices go out. The command checks the data and runs the example. A passing result still requires review, including replacing the sample credit.

1. Rename the folder to your stable factory ID. In `manifest.json` follow [schema 1](skills/rigger/references/blueprints.md#schema-1). Pick distinct factory and workflow IDs, a stable version, compatible Core range and factory contract. List required and optional skills even if empty. Give each input a question, each output a check and each workflow a possible improvement.
2. In `fixture.json` match the ID, version and source IDs. Invent every record. Choose `at-least` or `at-most`, an integer limit, a metric and distinct named items with integer values. List the expected selected names in input order. Include a passing case and a hold. See the [installed fixtures](skills/rigger/fixtures) for other supported rules. New executable logic belongs in a separate Core proposal. Keep `synthetic` true and `authority` set to `draft-only`. Use short lowercase IDs for the human approver and the action that requires their permission. Core always marks approval as required.
3. Replace the sample credit in `credit.json`. Give a public attribution name or handle, origin, terms or license identifier and matching ID and version. Include only work you can share. Identify adaptations, permissions and required notices in the pull request. Specify terms that allow redistribution of the example and its inclusion in Rigger. A submission does not establish a repository-wide license.
4. Run the validator against your folder. Check the expected draft and every hold. Try changing one input across the boundary. For the library sample, change Book B to seven days, add it to `expected` and add a six-day Book C to keep a hold.

## Version a change

Keep the factory ID and workflow ID stable. Use the same version in all three files. A Blueprint has its own version independent of the Core release. Core checks for a higher version on updates. Use this convention to tell reviewers what changed.

| Change | Example | What to explain |
| --- | --- | --- |
| First submission | `1.0.0` | What another team can try with invented data |
| Patch | `1.0.0` → `1.0.1` | A correction that preserves inputs and decisions |
| Minor | `1.0.0` → `1.1.0` | An optional role or example that existing teams can skip |
| Major | `1.0.0` → `2.0.0` | A new required source or changed decision rule and how to migrate |

For an installed starter, copy its files into the submission layout below. Preserve the original credit and notices. If there is no credit file, confirm attribution and terms with the maintainer. Check the proposed update against a trusted checkout that still contains the previous version. Replace `YOUR-ID` with the factory ID and `INSTALLED-NAME` with the starter filename without `.json`. They can differ.

```sh
python3 -I -B skills/rigger/scripts/contribute.py submissions/YOUR-ID --update INSTALLED-NAME
```

For a proposal still in review, revise the same pull request. For a private library copy, use the [exchange update preview](skills/rigger/references/exchange.md#receive-preview-and-update).

## Open a pull request

Create a branch from the default branch. Submit only three regular UTF-8 JSON files, each at most 256 KiB. Keep review notes in the pull request. Propose changes to Core or this guide separately.

| File under `submissions/YOUR-ID/` | Installed location after maintainer review |
| --- | --- |
| `manifest.json` | `skills/rigger/blueprints/NAME.json` |
| `fixture.json` | `skills/rigger/fixtures/NAME.json` |
| `credit.json` | `skills/rigger/credits/NAME.json` |

Open the pull request against the default branch. Copy the [Blueprint pull request template](.github/PULL_REQUEST_TEMPLATE/blueprint.md) into the description. Include the version change, validation result, a boundary case, reuse terms and any manual checks. No prior contact or private tools are needed.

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

For a newer version of an existing local copy, replace `add` with `update`. Review the diff and example. Follow [private Blueprint exchange](skills/rigger/references/exchange.md#receive-preview-and-update) for separate decisions to save the library copy and use it in a workspace. Keep the preview private. A team can decline an upgrade and continue using its pinned version.

## Maintainer review and adoption

Inspect the whole diff before running anything. Reject links, binaries, extra files, commands, misleading authority claims or sensitive content. Run the **trusted base** validator on just the submitted folder. Pattern checks cannot prove privacy, safety, suitability or rights. Verify the example against the stated purpose, independently check a boundary case, review reuse and naming conflicts, and resolve rights and notice requirements with the project owner before accepting.

Convene the four [Board reviewers](skills/rigger/references/blueprint-review.md#convene-a-review) before adoption. Record the decision separately from the three submitted files. Update the Pages catalog and run `python3 -I -B skills/rigger/scripts/exchange.py audit` after adoption.

For a reviewed addition, move the three files to the installed locations above. Preserve the installed filename on updates. Retain all required notices. Add an entry to the [starter guide](skills/rigger/references/starters.md). Run `python3 -I -B skills/rigger/scripts/examples.py all` and `python3 -B -m unittest discover -s tests -v`. Verify setup preview, opt-in and upgrade in a disposable home.

After a release, users can discover the name with `$rigger setup`, inspect its manifest, fixture and credit, and request an offline demonstration. A contribution grants no execution authority. Only an explicit choice saves a private layout. Updating Core makes newer starters available. [Preview an upgrade](skills/rigger/references/blueprints.md#use-and-upgrade) against the selected workspace, review differences and approve it separately. Old runs stay pinned.
