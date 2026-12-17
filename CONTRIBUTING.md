# Contribute a Blueprint

Anyone can open a pull request. Start with a workflow you know. A lending library, a neighborhood cleanup or a rehearsal schedule is welcome. You only need a checkout and Python 3.9 or newer to try the process offline.

## Start from a working example

From the repository root, copy the [three-file template](examples/blueprint-template) to a new folder. Use a trusted checkout for the validator, even when reviewing someone else's files.

```sh
mkdir -p submissions
cp -R examples/blueprint-template submissions/library
python3 -I -B skills/rigger/scripts/contribute.py submissions/library
```

The library example selects Book A at seven days overdue, holds Book B at six, then explains the hold after a simulated approval. No notices go out. The command checks the data and runs the example. A passing result still requires review, including replacing the sample credit.

1. Rename the folder to your stable factory ID. In `manifest.json` follow [schema 1](skills/rigger/references/blueprints.md#schema-1). Pick distinct factory and workflow IDs, a stable version, compatible Core range and factory contract. List required and optional skills even if empty. Give each input a question, each output a check and each workflow a possible improvement.
2. In `fixture.json` match the ID, version and source IDs. Invent every record. Choose `at-least` or `at-most`, an integer limit, a metric and distinct named items with integer values. List the expected selected names in input order. Include a passing case and a hold. See the [installed fixtures](skills/rigger/fixtures) for other supported rules. New executable logic belongs in a separate Core proposal. Keep `synthetic` true and `authority` set to `draft-only`. Use short lowercase IDs for the human approver and the action that requires their permission. Core always marks approval as required.
3. Replace the sample credit in `credit.json`. Give a public attribution name or handle, origin, terms or license identifier and matching ID and version. Include only work you can share. Identify adaptations, permissions and required notices in the pull request. Specify terms that allow redistribution of the example and its inclusion in Rigger. A submission does not establish a repository-wide license.
4. Run the validator against your folder. For an update use `--update INSTALLED-NAME` against the previous package, retain both IDs and increase the version across all three files. Submit only the three regular UTF-8 JSON files under `submissions/YOUR-ID/`, each at most 256 KiB. Open a pull request against the default branch with the use case, expected output, validation result and checklist. No prior contact or private tools are needed.

## Submission checklist

- [ ] The example works offline from invented data. No private paths, identifiers, credentials, real records or service access.
- [ ] Dependencies, source questions, compatibility and review checks are explicit.
- [ ] First draft, simulated approval, improved draft and remaining human decision are clear.
- [ ] No scripts, hooks, installers, injected instructions, new permissions or automatic actions.
- [ ] Attribution, rights, redistribution terms and any notices are ready for review.

## Maintainer review and adoption

Inspect the whole diff before running anything. Reject links, binaries, extra files, commands, misleading authority claims or sensitive content. Run the **trusted base** validator on just the submitted folder. Pattern checks cannot prove privacy, safety, suitability or rights. Verify the example against the stated purpose, independently check a boundary case, review reuse and naming conflicts, and resolve rights and notice requirements with the project owner before accepting.

For a reviewed addition, move the manifest, fixture and credit into `skills/rigger/blueprints/NAME.json`, `skills/rigger/fixtures/NAME.json` and `skills/rigger/credits/NAME.json` respectively. Preserve the installed filename on updates. Retain all required notices. Add an entry to the [starter guide](skills/rigger/references/starters.md). Run `python3 -I -B skills/rigger/scripts/examples.py all` and `python3 -B -m unittest discover -s tests -v`. Verify setup preview, opt-in and upgrade in a disposable home.

After a release, users can discover the name with `$rigger setup`, inspect its manifest, fixture and credit, and request an offline demonstration. A contribution grants no execution authority. Only an explicit choice saves a private layout. Updating Core makes newer starters available. [Preview an upgrade](skills/rigger/references/blueprints.md#use-and-upgrade) against the selected workspace, review differences and approve it separately. Old runs stay pinned.
