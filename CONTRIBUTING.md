# Contribute a Blueprint

Share one job another team can repeat. Include an offline example that shows when to proceed and when to stop.

[Try the example](#start-from-a-working-example) · [Update a starter](#version-a-change) · [Open a pull request](#open-a-pull-request)

## Start from a working example

Use Python 3.9 or newer in a trusted Rigger checkout. From the repository root, copy the [library example files](examples/blueprint-template) into a new folder. If `submissions/library` already exists, use a fresh checkout.

```sh
mkdir -p submissions
cp -R examples/blueprint-template submissions/library
python3 -I -B skills/rigger/scripts/contribute.py submissions/library
```

The sample library drafts reminders for books at least seven days overdue. **Book A** is seven days overdue, so it goes in the draft. **Book B** is six days overdue, so it waits. The example sends nothing.

### Check the cutoff

In `fixture.json`, change Book B to seven days. Add Book C at six days. Run the last command again. It should fail because the expected draft still lists only Book A.

Add Book B to `expected` and rerun. A and B should now appear in the draft and C should stay on hold. A passing example still needs review.

## Make it your own

Create a branch from the default branch. Rename the folder to your factory ID. Edit the same three files.

- **[manifest.json](examples/blueprint-template/manifest.json)** — Describe the job, roles, inputs, result and checks. Choose distinct factory and workflow IDs. See [schema 1](skills/rigger/references/blueprints.md#schema-1) for required fields.
- **[fixture.json](examples/blueprint-template/fixture.json)** — Invent the records. Match the source IDs. For this example, use `at-least` or `at-most` with an integer limit and distinct item names. List the expected selections in input order. Keep `synthetic` true and `authority` set to `draft-only`. Name the human approver and the action they control.
- **[credit.json](examples/blueprint-template/credit.json)** — Replace the sample credit. Name the author, origin and reuse terms. Check permission to redistribute the example with Rigger.

Use the same factory ID and version in all three files. Run the validator on the renamed folder. Keep private records, account details, local skill bindings and run history out of the submission.

## Version a change

Start at `1.0.0`. To update an installed starter, copy the installed files into the [submission layout](docs/blueprint-maintainers.md#review-a-blueprint-submission). Preserve credit and notices. If the credit file is missing, confirm the attribution and terms with the maintainer before preparing it.

Keep the factory and workflow IDs. Increase the patch for a compatible fix, the minor for an optional addition or the major for a breaking change. Explain how to migrate.

Use a trusted checkout with the old version installed. Replace `YOUR-ID` with the factory ID and `NAME` with the installed filename without `.json`. They can differ.

```sh
python3 -I -B skills/rigger/scripts/contribute.py submissions/YOUR-ID --update NAME
```

## Open a pull request

Copy the [PR template](.github/PULL_REQUEST_TEMPLATE/blueprint.md) into the description and replace the prompts with your answers. Target the default branch. Submit only the three regular UTF-8 JSON files in your folder, each at most 256 KiB. Propose new executable logic separately.

### What evidence should I bring?

Describe the problem, the draft, the failure you tested and how you’d handle the same job by hand. Include the command, result, version, notices and limitations. Say which independent checks are missing. An invented example is enough to request review.

For reassessment, link shareable evidence of real use, a change and a rerun. Keep raw evidence private. The [Blueprint Review Board](skills/rigger/references/blueprint-review.md) assesses the version. To challenge a rating without changing files, open an issue with a safe reproduction.

[Review or preview a submission](docs/blueprint-maintainers.md) · [Edit Rigger documentation](docs/markdown.md)
