# Writing for Rigger

The [voice guide](voice.md) is a starting point. Write for someone deciding whether to trust their assistant with a real job. Choose one thing that person should be able to do after reading.

## How we work

Our [Content discipline](content.json) has two factories. Editorial owns the writing. Verification checks what we can support. One person or assistant can take several roles. The layout describes the work and the permitted handoffs. It grants no access and runs nothing by itself.

| Workflow | What it produces | What we check |
| --- | --- | --- |
| web | Homepage copy or a field story | Can someone recognize a decision from their own work and see the difference a correction makes? |
| readme | A short introduction and a first task | Can a new reader get the documented result using just the supplied instructions? |
| guides | A task someone can repeat | Is there an expected result and a way to handle missing evidence? |
| check | A review of the draft against its sources | Which claims did we reproduce, which are illustrations and which should we remove? |
| discovery | A review of the current website candidate | Can readers find a complete answer? Do the links, indexing instructions and root guide agree? |

Start with a real observation you have permission to use, or clearly identify a hypothetical situation. Find the moment where the wrong answer would matter. The writer decides how much of the story to tell. The editor looks for the first sentence that sounds like a brochure and the first conclusion the evidence cannot support.

Pass only the reviewed draft and its permitted sources to verification. Try the prompt or command. Include a case where something is missing. Keep the evidence even when the page needs only a sentence. For web changes, follow the [site review instructions](README.md). Publication remains a separate decision.

## Try a change before teaching it

Keep feedback with the private run. Record the original line, the proposed or accepted replacement, the reason, its source and which readers it might help. Distinguish a reader’s words from an editor’s inference. A new draft is a proposal.

When the owner approves a precise lesson and its audience, use the [workspace decision process](../skills/rigger/references/shared-knowledge.md). Try the lesson on a different piece. Ask a reader what they could now do and what they would still need to check. Preserve counterexamples. Revise or withdraw a lesson that stops helping and inspect which previous drafts used it.

## Use this layout in a separate checkout

The JSON is a portable description of Rigger’s editorial work. To try it, provide it to the [workspace helper](../skills/rigger/references/workspaces.md) with the create command, then inspect the returned workspace with structure. Bind the specialist IDs to skills and sources you trust. A new workspace has no private decisions, history or publication permission. Reuse your existing workspace ID on later runs.
