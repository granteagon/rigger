# Can a newcomer contribute a Blueprint and recover an installation?

**Validated for Rigger Markdown documentation.** On December 24, 2026, four independent AI reviewers on the [Blueprint Review Board](../skills/rigger/references/blueprint-review.md) agreed that Content Team 1.0.0 met this level. An independent team would need to repeat the result on another project before the Board could consider Proven.

The released guide left out a step for replacing a manual installation. In our first revision, the update guide sent readers to a command that correctly refused to replace an existing installation. The installation guide sent them back to Updates.

We kept the safeguard. The [manual instructions](install.md#by-hand) now tell readers how to back up the old copy, move it aside, check the new one and recover if the check fails.

## What changed?

We compared [the released guides](https://github.com/granteagon/rigger/tree/v1.4.0) with the same tasks after editing. Content and Design reviewed the task separately, then agreed on the result a reader should reach. We ran the technical examples and used Humanizer for the final edit.

| Task | Before | Revised |
| --- | --- | --- |
| Find the contribution link in the [README](../README.md) | Line 164 | Line 5 |
| Reach the first [offline command](../CONTRIBUTING.md) | Line 24 | Line 12 |
| Choose personal or project [installation](install.md) | Scope explained after the command | Scope explained first |
| Find [Core rollback](updates.md#undo-a-core-update) | Line 80 | Line 37, with a direct link |

The first edit dropped a credit requirement for returning contributors. We restored it and added a review step. Start directly at each action and check what the reader needs before proceeding. That check exposed the manual replacement loop on the second task.

## What did we test?

- **Contribution.** In a disposable checkout, Book A entered the draft and Book B waited. Moving B to day seven broke the old expectation. Correcting it selected A and B, held C and authorized no contact. We also made the [PR questions](../.github/PULL_REQUEST_TEMPLATE/blueprint.md) visible outside raw Markdown.
- **Recovery.** A clean copy reported Core 1.4.0 without starting a task. A second copy stopped. We moved the old directory aside, installed and verified a replacement, then restored the original with a local test file intact.

We repeated both exercises on the released and revised files. The commands worked in both. The improvement was in finding them and explaining what to do when a check failed.

## What can the timings tell us?

Three fresh AI readers each tried both tasks once in Chrome with a local GitHub-style Markdown preview. The timer ran from the first page request until the reader opened the PR template or selected the rollback command. We also checked the layouts at 390 and 1200 pixels.

| Starting page and goal | Released | First retest | Final retest |
| --- | ---: | ---: | ---: |
| README to PR template | 30.1 s | 9.7 s | 18.4 s |
| Install to Core rollback | 12.3 s | 6.5 s | 10.9 s |

All three readers reached both targets. The final reader still paused at `$rigger check` before finding the offline version command. The timings include tool and model delays. The browser can expose page text before the first screenshot. These internal simulations cannot establish how quickly a person would finish or what customers would understand.

To repeat the comparison, use `e422a90`, `a98f5ee` and `6018b60`. Give each reader only the entry point and task. Ask them to explain the hold, which files to submit, how to check an installation offline and which command restores the factory without changing the Core version. Record their first hesitation before showing them the expected answers.
