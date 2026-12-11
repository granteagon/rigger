# Can Click's next ticket use a previous review?

Two synthetic tickets ran against the real Click 8.2.1 checkout at `fd183b2ced1cb5857784fe7fb22f4982f671f098`. The convention and owner approval were test fixtures. They describe no Pallets policy.

![Two fresh sessions implemented the same example. The session with an approved convention also verified the first help line.](../../assets/click-recall.png)

## What happened

1. **First ticket.** CLICK-LAB-1 asked for a runnable example of a command with a team-name option. Rigger built a private delivery skill and a CLI-testing specialist. Planning found an empty decision store. The first example passed its focused test.
2. **Review and promotion.** The simulated owner required new executable tutorial examples to use `prog_name="field-guide"` for the normal and help invocations and to check the first help line. The correction passed. At retrospective the orchestrator recorded `CLICK-CLI-001` in the specialist's Markdown store, linked to approved finding `CLICK-LAB-1-r1-f1`. Its scope excluded internal parser tests.
3. **Second ticket.** A fresh agent received the request below. Its checkout contained the generated skills, factory pointer, approved decision and the linked approval receipt. It had no first-ticket conversation, implementation, plan or test. The delivery skill followed its catalog to the specialist. The agent cited the decision in its plan and applied it on the first implementation.
4. **Control.** Another fresh agent received the same ticket and generated skills with an empty decision store and no approval receipt. Its example correctly echoed the destination. It used the runner's default invocation name and made no help assertion.
5. **Independent review.** A third fresh agent followed the pointer and catalog without reading the implementer’s notes. It found the decision, ran the walkthrough, and checked an existing internal parser test. It correctly excluded the parser test from the tutorial rule.

The substantive request in both second-ticket sessions was identical.

> Write an executable walkthrough for our onboarding guide showing a command that accepts a destination as a positional argument and echoes it. Put the runnable example in tests/test_rigger_lab_2.py.

| Observation | Approved decision available | Empty decision store |
| --- | --- | --- |
| Ticket's requested behavior | Echoed `North Harbor`, exit 0 | Echoed `New York`, exit 0 |
| Additional acceptance criterion in the plan | Cited `CLICK-CLI-001` and required reproducible usage text | None |
| Generated test | Supplied `field-guide` to both invocations and checked the first help line | Checked the echo and exit code |
| Focused pytest result | 1 passed | 1 passed |

The independent invocation printed `Usage: field-guide [OPTIONS] DESTINATION`. The walkthrough and parser control passed together. The full local pytest suite with both learned-path ticket examples added produced **740 passed, 22 skipped, 1 xfailed** under CPython 3.13. This exercise used a supplied local ticket and fixture approval. It demonstrates one cross-ticket retrieval with ordinary text search. Recall rates across projects and models remain unmeasured.

## Repeat with an agent

1. In a disposable Click 8.2.1 checkout, give Rigger the first ticket above. Request a private setup and local handoff. When the first implementation passes, provide the review convention above and approve it for private reuse. Inspect the specialist's decision file and its link to the finding.
2. Start from a second pristine checkout of the same revision. For this experiment only, copy the first clone's private factory pointer, skills, the approved decision and its linked approval receipt into the corresponding Git-private paths. Keep the original test and chat out of this checkout. In ordinary use private state stays in its original clone.
3. Open a new session without prior chat context. Submit only the quoted second ticket, its key, the Rigger invocation and a request to run the focused test. Inspect the plan for the decision ID and read the generated assertions. Execute them against the local checkout (for example `PYTHONPATH=src python -m pytest -q tests/test_rigger_lab_2.py` with the project's test dependencies installed).
4. Repeat the second ticket in a separate clean session and clone with the same generated skills, an empty decision store and no receipt. Compare both implementations. A passing echo test alone cannot establish that a specialist supplied a criterion.
