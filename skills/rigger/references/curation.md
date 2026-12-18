# Turn a useful check into a Blueprint

> The librarian used to correct my reminder list. Did checking the age of each loan help? Could another library use that check?

Start with the owner's permission for one workflow, specific completed runs and one measure of success. Each owner works in their own workspace. Never search other histories or ask for a copy of another workspace. Use invented records for tests. Get permission for the source and intended audience before a real pilot.

Use `python3 -I -B "<skill-directory>/scripts/curate.py" OPERATION SPACE WORKFLOW`. Replace the last three arguments. Supply one JSON object on standard input. Keep all inputs, reports, previews and approval records private.

## Compare the same job

Use `nominate`. Replace the sample run IDs with the owner's selections. Include 2 to 100 runs in total with at least one in each group. Put each run in only one group.

```json
{
  "job": "loans",
  "criterion": "accuracy",
  "before": ["SPACE/RUN-A"],
  "after": ["SPACE/RUN-B", "SPACE/RUN-C"]
}
```

Use [review traces](workspaces.md) saved with `reviewed --trace` and completed through `learning`. In this example, a reviewer recorded `accuracy` as `fail` when a draft needed correction and `pass` when it did not. Both corrected and uncorrected final drafts were ready. The later reviews also recorded an `age` check. Do not invent missing observations.

Read the private shortlist and exclusions. Rigger compares recorded skill use, checks and incoming handoffs. It needs a correction in the earlier group, a practice absent there, at least two later successes with that practice and a lower correction rate. It excludes results tied to local voice or cited decisions. Missing evidence can leave the list empty.

Check the exceptions and other practices. The later loans might have been easier to review. A new reader skill might explain the improvement. The comparison cannot establish cause. Leave local preferences and unexplained wins private.

## Choose, edit or decline

Use `select`. Replace `NOMINATION` with the previous **object** and `CANDIDATE` with the check's shortlist ID. Write all six fields in your own words. Name the capability a recipient needs. Omit private skill names and instructions.

```json
{
  "nomination": "NOMINATION",
  "candidate": "CANDIDATE",
  "wording": {
    "trigger": "Review overdue loan reminders.",
    "technique": "Check the number of days overdue.",
    "capability": "table-reader",
    "verification": "Include loans at least seven days overdue.",
    "failure_case": "A six-day loan stays on hold.",
    "limits": "Ask the librarian about exceptions."
  }
}
```

Keep the input and returned `selection`. To edit, change the wording and select again. To decline, use `reject` with just `nomination` and `candidate`. This saves a private rejection for this nomination. Rigger checks current access and evidence again. If either changed, stop and review the scope.

## Test a new case

Use `export` without approval. Replace `CHOICE` with the full selection **input object** and `SELECTION` with its returned ID. Use a new Blueprint ID and workflow ID. Write an invented example and a separate fresh case with different items. Include a counterexample in each.

This packet is fictional. Its credit and review answers apply only to the test. For real work, verify the author, origin, notices and redistribution terms. Set any unresolved review answer to `false`. Keep the practice on hold if it needs private context, separately licensed code or new Core behavior. Confirm that the declared comparison tests the technique before setting `matches_check`.

```json
{
  "choice": "CHOICE",
  "selection": "SELECTION",
  "package": {
    "id": "loan-review",
    "workflow": "check-loans",
    "optional": ["voice-review"],
    "sources": {"loans": "How many days overdue is each loan?"},
    "example": "Prepare a list of overdue books for the librarian.",
    "credit": {
      "author": "Fixture librarian",
      "origin": "Original invented records",
      "terms": "Synthetic test permission for redistribution."
    },
    "fixture": {
      "synthetic": true,
      "rule": "at-least",
      "limit": 7,
      "metric": "days overdue",
      "needs_permission": {"approver": "librarian", "action": "contact-borrowers"},
      "records": [{"item": "Atlas", "value": 7}, {"item": "Guide", "value": 6}],
      "expected": ["Atlas"]
    }
  },
  "fresh": {
    "records": [{"item": "Map", "value": 8}, {"item": "Novel", "value": 5}],
    "expected": ["Map"]
  },
  "review": {
    "audience": "Test recipients",
    "privacy": true,
    "redistribution": true,
    "independent": true,
    "data_only": true,
    "matches_check": true
  }
}
```

Inspect `clean_check`. Rigger validates the contribution and previews an import in a disposable home. Without the filter, both Map and Novel appear. With it, only Map qualifies. Core can also compare hold reasons for packing and returns or distinguish repeated notices from distinct settlements. The [team examples](starters.md) also test a brand-specific edit, a mobile contract or a duplicate execution notice. A simulation cannot establish how well a real skill works.

Check the simulated capability matches. Ask the recipient to verify that a local skill can read the table and reproduce the expected result. Map its local name to `table-reader` during [adoption](exchange.md). Stop if that skill is missing. Without `voice-review`, a person can review the draft.

## Approve just the export

Read the entire `diff`, including the fixture, verification checks and attribution. Look for identifiers, paths, voice samples, decisions and indirect clues. Automatic screening can miss paraphrases and short values. Resolve every hold. Confirm the intended audience with the owner.

Only after separate owner approval, repeat the same export input with `--approve DIGEST` using the preview's `digest`. A selection ID cannot approve an export. If the source, wording or recipient changes, review a new preview.

Only the resulting manifest, fixture and credit form the bundle. Export writes it to standard output. It grants no access and does not upload, install, activate or publish anything. Keep distribution and [recipient approval](exchange.md) separate.
