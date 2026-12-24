# Design for Rigger

Design owns what a reader sees first, what they can do next and how they know it worked. Content owns the message and its evidence. Both use [one brief](content.md#one-brief-for-content-and-design) for the website, README and guides.

For all user-facing Markdown, apply the [Markdown review](../docs/markdown.md) before handoff.

## Two independent readings

A website request starts both disciplines. The coordinator gives two fresh reviewers the same original request, previous revision, reader evidence and constraints. Neither sees a proposed solution or the other assessment. Content records the reader’s question, promise, evidence, next action and a way the words could mislead. Design records the expected first impression, reading order, main action, small-screen risk and a way the layout could mislead.

Save each assessment separately with its author and source revision. If either is missing, influenced by the other, or based on an older request, repeat that reading before planning. If separate reviewers are unavailable, report the gap. Never describe a self-review as independent.

Only then compare the two readings. Record where they differ, what evidence breaks the tie and what will settle a remaining question. The strategist and design lead agree on a single Keep, Change, Prove brief. Give it a reader goal and an observable failure. Reopen it when the task changes.

## Five creative responsibilities

1. **Art direction.** Choose how the page should feel and why. Show what type, color, illustration and spacing contribute to that impression.
2. **Information architecture.** Decide which question the largest text answers. Place the primary action beside its context. Trace the path from first impression to evidence and next step on both screens.
3. **Creative exploration.** Render at least two viable approaches to the same task. Change the composition or sequence, beyond colors or copy. Identify what each gains and risks. For a small edit, compare two treatments of the affected section in context.
4. **Independent critique.** A fresh designer receives the reader task, constraints, rendered options and prior version without the authors’ preferences. Record the first thing they notice, the first action they try, what misleads them and which direction they recommend. Return specific failures for repair.
5. **Visual acceptance.** The design lead compares matching states at phone and desktop widths. Record the revisions, observed differences, chosen direction, tradeoffs and rejected alternative. Show how the result improves the reader’s task. Keeping the old version requires the same comparison. Repeat affected checks after repairs.

For instance, a working demo can reveal a team’s decisions sooner than an illustration. It can also make the whole product look like a billing tool. Check whether the first screen explains the product before asking the reader to choose a price.

## Review the rendered work

| Responsibility | What to try | What to record |
| --- | --- | --- |
| Visual hierarchy | Read the largest headings with the small labels covered. Then follow the headings in document order. | Where the subject, benefit or next step becomes unclear. |
| Interaction | Use each choice. Change your mind, switch views and recover from unavailable actions. Compare what a control promises with what happens. | Starting state, action, expected and observed result. |
| Accessibility | Follow the page with a keyboard. Inspect focus, names, reading order, contrast and text alternatives. Try enlarged text. | Which task is blocked, on which control and under what conditions. |
| Responsive layout | Compare the same content at phone and desktop widths. Check long commands, tables, illustrations and wrapped links. | Widths tested and any clipping, hidden information or unexpected reordering. |
| Visual regression | Compare matching states with the previous version at the same width. Separate intended changes from lost behavior. | Both revisions, screenshots or observations, and reasons for each difference. |

For Markdown, inspect a rendered copy as well as the source. Follow a link, read a table and check what a reader would copy. Record the renderer. A local preview can differ from GitHub.

## Return a problem to its owner

Record the candidate revision, failing action and expected result. Keep the design review open. Content repairs wording or order. Design repairs layout or controls. If the brief changes, revisit the plan together. Record the replacement candidate, then repeat the failed action and the surrounding reader journey. A previous pass covers only its own revision.

For example, if a price decision disappears when a reader switches to Terminal, replay both trial choices after the fix. Confirm that the final message respects each answer. Keep approval separate from the choice of view.

Only send a reviewed candidate and permitted evidence to technical verification. A missing check stays open. Record any untested conditions. The release owner decides whether to accept new visual baselines or publish.

## How the workflows connect

The [workspace layout](content.json) separates the two opening reads. Start **content-assess** and **design-assess** independently. The coordinator checks both reviewed records against the request and starts one **design-plan** with the two permitted summaries. Core does not combine incoming runs. The coordinator owns this check.

Pass the reviewed brief to **web**, **readme** or **guides**. Each sends its rendered alternatives to **design-critique**, then **design-review** handles acceptance. Only reviewed work goes to **check**. Public pages continue to **discovery**. Core checks the sender’s review status and declared handoff. The reviewers judge the evidence. A new draft requires a new verdict. Keep earlier records intact.
