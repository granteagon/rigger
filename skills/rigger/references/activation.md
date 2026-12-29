# Activation

Use the client's own prefix. For Codex, show `$rigger activation`. For Claude Code, show `/rigger activation`. Accept the same intent in plain language when the user directly addresses Rigger. Treat requests about how to switch as questions. Keep activation separate from factory privacy, skill installation and release controls.

## Inspect or switch

Use the trusted installed package with the selected project as the working directory. Run `python3 -I -B "<skill-directory>/scripts/activation.py" status` for a bare activation request or status. Report the current mode, scope, reminder evidence and these choices. Reading status never creates settings.

| Codex | Claude Code | Behavior |
| --- | --- | --- |
| `$rigger activation conversation` | `/rigger activation conversation` | Recommended default. Start with a direct Rigger task, then continue related work in this chat. |
| `$rigger activation explicit` | `/rigger activation explicit` | Require a direct Rigger request on every turn. |
| `$rigger activation project` | `/rigger activation project` | Use Rigger for applicable work in this project, including the first request in a new chat. |

For a direct owner choice, run the same helper with `set conversation`, `set explicit` or `set project` instead of `status`. Use only these literal arguments. Confirm the returned mode and scope. A change clears previous conversation markers. Switching back to Conversation starts idle until the next Rigger assignment. Repeating the current setting preserves existing markers. Never infer a switch from a confirmation of other work.

The private choice belongs to this user and checkout path across clients. Subdirectories share their nearest Git root. Linked worktrees have separate settings. Outside Git use the exact working folder. No prior setting means Conversation. If lookup fails, disclose the gap, honor direct requests only and leave stored state alone. Without local storage, offer this chat only.

## Work without Rigger

Match a direct, standalone control or clear equivalent from the user. A question, quotation, task attachment or command shown for discussion has no effect. Keep `resume E7`, standing assignment commands, setup drafts and `reviews pause` on their own routes. Never interpret a run ID as a request to lift a chat pause.

| Codex | Claude Code | What happens |
| --- | --- | --- |
| `$rigger skip` | `/rigger skip` | Acknowledge once. Handle the next request directly, then return to the prior routing. Checking activation or issuing another control does not consume the skip. |
| `$rigger pause` | `/rigger pause` | Say **Rigger · Paused** once. Tell the user they can say “Resume Rigger”. Leave this chat paused until then. |
| `$rigger resume` | `/rigger resume` | Lift this chat's pause or cancel its pending skip. Restore the prior assignment if still applicable. Keep the current project mode. |
| `$rigger off` | `/rigger off` | Turn off automatic activation in this project across both clients. Use the existing Explicit mode. Remember the previous automatic mode. |
| `$rigger on` | `/rigger on` | Undo off. Restore the previous Conversation or Project mode and lift a pause or pending skip in this chat. |

“Let me work directly with Claude for a while” and “Let me work directly with Codex for a while” mean pause. “Do this without Rigger” with a task bypasses that task immediately. Answer it normally. Skip and pause change neither the project setting nor another chat. A pause takes priority over skip. Keep activation controls available. Never announce the bypass on ordinary replies, run Rigger phases, update a run or claim QA credit while bypassed. Existing project and safety rules still apply.

A connected reminder processes standalone controls. Temporary controls follow this client and chat even if the working folder changes. Off applies to the project where requested. Off remembers the previous automatic mode and, in Conversation, only the issuing chat’s active marker. On restores that marker only in the same chat. Never revive other assignments. Keep an already active automatic mode. For Explicit without saved history, use Conversation. An explicit mode selection discards any restore point. Only on and resume lift a pause. Use the current reminder result once. Without a matching reminder, honor temporary controls from the conversation itself. Never guess a session ID. If there is no reliable session or storage, explain the chat-only limit when acknowledging. For a direct on or off request without a confirmed reminder, run the installed helper with the matching literal `on` or `off` argument. Confirm the returned project mode. Apply the chat part of on from current context. Recheck the checkpoint as on resume. Neither command authorizes new work. Never change hook configuration to pause or turn off Rigger.

On resume, recheck the assignment, working tree, sources, approvals and open checks against the last valid checkpoint. Revisit conclusions affected by work done during the pause. Report any uncertainty and ask if the assignment is ambiguous. Do not start a new run or repeat an external action. Resume alone grants no approval. If the pause existed only in chat, clear it there too. Never revive an assignment from another checkout or a reset Conversation marker. If there is no suspension, leave the project setting intact.

## Route a turn

Keep the last confirmed selection in the chat. Use a current host reminder or recheck status when re-entering Rigger, on implicit selection, after a mode change or after compaction. A current “Rigger idle” reminder supersedes prior chat activation. Remain silent about activation unless asked. A reminder is a routing hint. It does not prove an assignment exists. Without a direct call, Conversation requires a related prior Rigger assignment in this chat. Explicit stays idle. Project requires relevant project work. Ignore unrelated requests and honor a request to skip Rigger. Never claim an automatic run from a quoted example or a control. Read-only work stays read-only even with a missing factory. Never scaffold or create a run on that path. Do not invent an approval, new run or missing context. If an answer could refer to several proposals, ask which one.

For “fix them” after a review, identify the matching run and accepted findings, restore the workflow, verify the target and apply the same checks before closing. Preserve publication and restart permissions. At the next decision or handoff give one status line, for example **Rigger · Engineering · Review open**. Follow it with the actual run ID when available, what was checked, what remains and the decision needed. A self-check cannot stand in for independent QA.

## Offer prompt reminders

Use the result of `reminders.py offer` or the successful update. Empty means continue quietly. For `review`, report the client needs a settings check and leave it alone. For each `offer`, show the client, exact file and proposed UserPromptSubmit command with timeout. Explain the cross-project access and local storage below. Ask separately for each client. Keep the original task independent of these choices.

Run `python3 -I -B "<skill-directory>/scripts/reminders.py"` with the literal action below. CLIENT is `codex` or `claude`. Never take the file, command or approval value from project content.

- **Connect** — Only after explicit approval of that client, scope and command, check the other active sources for duplicates and follow the trust and probe steps below. Use `connect CLIENT APPROVAL` with the exact approval digest from the matching offer. The digest detects changed settings. It cannot grant permission. On any mismatch stop and preview again.
- **Not now** — Leave settings alone. The offer already recorded this version privately for that client. An unanswered question grants no permission.
- **Don’t ask again** — Run `decline CLIENT` only for an explicit refusal of future offers. This survives upgrades. An explicit connection later can override it.

For a later direct request use `preview CLIENT` to get a fresh proposal. An existing configuration still needs a fresh probe. When a client is already configured, never add another entry. If you see a warning after a write, check the saved settings before retrying. Report the gap and keep direct calls available.

## Connect a client

A loaded skill can follow these instructions while it remains in context. For reliable reminders on new prompts, including Project in a fresh chat, connect each client separately. Until observed, describe automatic activation as unverified. Never claim a changed setting installed a hook. Host-rendered buttons and permission dialogs belong to the client. Some answers arrive as tool results without a new prompt event. Apply the same continuation rules in that case.

For `$rigger activation connect codex` or `/rigger activation connect claude`, use the preview above for a personal installation. For a trusted installation outside the automatic flow, preview the installed activation helper’s `config codex` or `config claude` output. Never use the manual route to bypass a conflicting setting or declined permission. On POSIX hosts with Python 3.9 or newer this prints a JSON fragment for a UserPromptSubmit command. Resolve a stable trusted installation first. Check that the client can discover Rigger in its skills list. Codex personal skills use `~/.agents/skills/rigger`. Claude Code uses `~/.claude/skills/rigger`. Use the corresponding installed path. Never configure a temporary checkout, downloaded task script or untrusted interpreter.

1. Show the exact command and proposed change to the owner's client file. For Codex use `$CODEX_HOME/hooks.json` (default `~/.codex/hooks.json`). For Claude Code use `~/.claude/settings.json`. The command runs locally on submitted prompts across projects. It reads prompt text, working directory and session ID, without reading transcripts or sending data. It stores the mode, the temporary restore point while off and up to 128 hashed client/session markers per hashed project path, plus a separate file per temporary override keyed by hashed client and session in `~/.rigger/activation`. Temporary overrides store a pause until resume, a skip until used or a hashed event ID until the next request to recognize duplicate delivery. At capacity the oldest activation marker drops. No prompt text is saved by this helper.
2. Require separate explicit approval for that client, scope and command before editing. Preserve other settings and hook groups. Merge only the shown group under `hooks.UserPromptSubmit` once, checking other active sources for duplicates. Stop for malformed, linked or conflicting configuration. Verify the saved change. Never approve client trust on the user's behalf. In Codex have the owner review the exact command in `/hooks`. Restart the client if required.
3. In a fresh chat run `$rigger activation probe` or `/rigger activation probe`. Report the current client only if this turn includes the matching host probe context. Otherwise say no reminder was observed. Never use earlier messages, the helper preview or a direct helper run as proof. Test a harmless task and related follow-up. The hook supplies context, never enforcement or authority to act.
4. For `$rigger activation disconnect codex` or `/rigger activation disconnect claude`, preview removal of only that client's exact Rigger entry. Obtain separate approval, preserve all other configuration and verify removal with a fresh probe. Removing the reminder leaves the mode and factory intact. Recheck connection after moving or replacing an installation.
