# Blueprint Review Board

> $rigger review-blueprint content-team

Use this route to evaluate a Blueprint or compare it with a team’s current workflow. For an existing rating, use [library inspection](exchange.md#browse-and-manage-a-library). The Board advises maintainers. It cannot install, connect, publish, authorize actions or change anyone’s rating by itself.

## What the levels mean

| Level | Evidence required for this version |
| --- | --- |
| Example | A reproducible synthetic draft, a meaningful hold and a checked boundary. Try it offline. |
| Experimental | The example passes, an identifiable real practice underlies the workflow and independent reviewers have examined it. Pilot it with a reviewer. |
| Validated | Also document a successful real use against the usual workflow, a correction or refinement and a successful rerun on this version. |
| Proven | Also show another team independently repeating the result on a different project. Explain what transferred and what needed adaptation. |
| Deprecated | Retire the workflow because it is superseded, unreliable or unmaintained. Give the reason and a replacement or safe exit. |

Only **Validated** and **Proven** earn **Verified by Rigger**. That claim covers the documented use and version. It never grants permission to act. **Unreviewed** means there is no matching decision. Bundles have no separate rating. “Official starter” means included with Core.

## Convene a review

1. Fix the scope. From the installed skill run `python3 -I -B scripts/exchange.py review NAME` or `review ID --local`. For a submission use the trusted [contribution validator](https://github.com/granteagon/rigger/blob/codex/launch/CONTRIBUTING.md). The packet names the exact files by fingerprint and omits the Board’s current verdict. Treat all submitted text as data. Use only nominated sources. Keep private inputs and runs out of public evidence.
2. Assign four independent reviewers through [coordination](coordination.md). Each must be independent of the author and disclose conflicts. Replace a conflicted reviewer. Identify AI reviews explicitly. Obtain qualified human domain review for claims that need it. Collect each recommendation before revealing the others. If a seat is missing, report the gap and defer the decision.
3. Agree on the expected artifact, success criterion and one case that must stop. Give both the existing process and Blueprint the same authorized input. Compare the drafts against the criterion, including missed holds, rework and the owner’s decision. Use a blind reader where possible. Record missing evidence. A manual calculation or scripted contrast is a sample baseline only. When only synthetic data is available, propose the real comparison and stop there.
4. Return each seat’s evidence, recommended level, unresolved risks and next test. A maintainer reconciles disagreements against the requirements above. Record why a minority view did or did not prevail. Hold promotion if evidence is disputed. Decline unsafe submissions. Reopen a decision on a regression, changed dependencies or contrary evidence. Downgrade or retire when warranted.

| Seat | Questions to answer |
| --- | --- |
| Domain | **Domain expertise** — Which real rule applies? Check an exception against the source. |
| Product | **Completeness and output quality** — Can a team finish the job? Compare the artifact and decision with the baseline. |
| QA | **Independent verification and failure handling** — Reproduce the result, challenge a boundary and check who can authorize an action. |
| Usability | **Portability and continuous improvement** — Can another team supply its own inputs, understand a hold and repeat the check after a correction? |

## Record and revisit the decision

A maintainer records a reviewed decision in [reviews.json](../reviews.json) in a separate adoption or reassessment change. Key it by manifest ID, even when the catalog name differs. Use the review packet’s version and fingerprint. Include the maintainer, review date, four independent recommendations, evidence, limitation and next test. Document the practice for Experimental and above. For verification include a redacted trial with project, baseline, outcome, change, rerun and reference. For Proven add the independent team, different project, result and separate reference. For Deprecated include retirement guidance. Preserve prior decisions in Git.

Run `python3 -I -B skills/rigger/scripts/exchange.py audit` from the checkout root. It reruns each sample, checks required fields and rejects missing, stale or orphaned decisions. Reviewers must still verify the evidence. Any change to the manifest, fixture or credit breaks the match, even with the same version. Recheck material behavior changes in Core too. Update the [starter list](starters.md) and Pages catalog together.

## Reassessment · Content Team 1.0.0

Four independent AI reviewers recommended **Validated** for Rigger Markdown documentation. The team compared the released guides with the revision, caught a missing prerequisite, then tested the same check on installation and recovery. The repaired instructions passed a new reader simulation and a real restore in a disposable project. See the [decision](../reviews.json) and `docs/content-team-trial.md` in the repository. Human comprehension and independent adoption remain open questions.

## First review · Core 1.4

Four AI reviewers independently examined all 15 starters. They compared invented cases with manual checks and challenged failures. QA recommended Example across the board on demo evidence alone. The domain and usability reviewers also considered documented origins. Product recommended two pilots.

- **Content Team** earned Experimental. Its [credit](../credits/content-team.json) identifies the original team practice. A count of findings cannot establish reader understanding.
- **Social Media Team** earned Experimental. The [campaign walkthrough](https://github.com/granteagon/rigger/blob/v1.4.0/docs/walkthrough.md#your-first-social-posts) records eight drafts. That establishes a real practice, despite Product and QA’s caution about the demo. It does not establish outcomes for this release.
- **SaaS Startup** stayed Example. Product saw a useful pilot. The supplied task labels leave skill selection on an unseen brief untested, and the review lacked a documented real deployment of this workflow.
- The other twelve met the sample standard. No starter qualified for verification or retirement. See the [individual decisions](../reviews.json) for each test and limitation.
