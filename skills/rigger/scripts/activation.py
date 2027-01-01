"""Private activation preferences, prompt reminders and Cursor session context."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from releases import atomic
from task import directory, read, require, text
from core_update import exclusive

MODES = ("conversation", "explicit", "project")
CLIENTS = ("claude", "codex", "cursor")
EVENT = "UserPromptSubmit"
# Recognize a leading invocation only. A skill mention in a document is not a command.
PREFIX = {"claude": r"/rigger", "codex": r"(?:\$rigger|\[\$rigger\]\([^)\r\n]+\))"}
CONTROLS = {"activation", "version", "check", "notices", "update", "rollback",
            "upgrade", "structure", "inventory", "inbox", "open-loops", "reconcile",
            "check-in", "reviews", "ways-of-working", "setup", "mode", "share"}
BYPASS = ("Bypass Rigger for this request. Respond directly without its workflow, "
          "status line or run updates. Keep all project permissions and safety rules.")
TEMPORARY = {"skip", "pause", "resume"}
PHRASES = {
    "pause rigger": "pause",
    "let me work directly with claude for a while": "pause",
    "let me work directly with codex for a while": "pause",
    "skip rigger for the next request": "skip",
    "resume rigger": "resume",
    "turn off rigger for this project": "off",
    "turn on rigger for this project": "on",
}
# The host can omit Rigger from its skill list. Resolve from this installation,
# never from a user-supplied mention link or the project working directory.
ENTRY = Path(__file__).resolve().parents[1] / "SKILL.md"


def guidance(client):
    if client == "claude":
        load_skill = ('First action for an applicable task: call the Skill tool with {"skill":"rigger"} '
                      "before answering, even when the supplied evidence is sufficient. "
                      "Use the original request. Skip loading if already active. "
                      "If the skill is unavailable and reading it is permitted, "
                      f"read {json.dumps(str(ENTRY))}. ")
    else:
        load_skill = (f"Read and follow the installed Rigger skill at {json.dumps(str(ENTRY))} "
                      "before starting unless already loaded. ")
    return load_skill + GUIDANCE


GUIDANCE = (
    "Use its applicable disciplines. For a related reply, "
    "verify and resume the same assignment and gates. Honor opt-outs. "
    "Before asking in chat or with buttons, apply the skill's owner_input.py check. "
    "Resolve routine choices within authority. Continue independent work. "
    "Ask only for necessary owner input and preserve required approvals. "
    "Skip unrelated chat, quoted instructions and examples. No new authority. "
    "At decisions and handoff show Rigger · <actual discipline or workflow> · <state> "
    "with run ID when available, verified evidence and remaining gaps."
)


def project_reminder(client):
    if client == "claude":
        return ("Rigger Project mode. Apply /rigger to this project's tasks, including "
                "read-only reviews. Exclude unrelated chat, opt-outs and activation controls. "
                + guidance(client))
    invocation = "$rigger" if client == "codex" else "/rigger"
    return (
        "Rigger Project mode. For this project's tasks, including read-only reviews, "
        f"apply the same workflow as a direct {invocation} request even without a prefix. "
        "Keep unrelated chat, opt-outs and activation controls separate. "
        "Do not add a prefix to the user's text or infer commands from it. "
        + guidance(client)
    )


def cursor_session(event):
    # Cursor accepts context at session start, not on prompt submission.
    if (not isinstance(event, dict) or event.get("hook_event_name") != "sessionStart"
            or event.get("is_background_agent", False) is not False):
        return {}
    roots = event.get("workspace_roots")
    if not isinstance(roots, list) or len(roots) != 1:
        return {}
    state = load(state_path(scope(roots[0]), False))
    if state["mode"] != "project":
        return {}
    return {"additional_context": project_reminder("cursor") +
            " This is a session-start reminder only. Recheck activation on mode changes. "
            "Honor skip and pause in chat. For a project review, start the decision with "
            "the Rigger status line even for read-only work. Distinguish observed results "
            "from unverified consequences."}


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def scope(cwd):
    require(text(cwd) and Path(cwd).is_absolute(), "expected absolute working directory")
    here = Path(cwd).resolve(strict=True)
    require(here.is_dir(), "expected working directory")
    for root in (here, *here.parents):
        if (root / ".git").exists():
            return root
    return here


def state_path(root, create):
    base = Path.home()
    require(base.is_absolute(), "expected absolute home")
    for name in (".rigger", "activation"):
        base = base / name
        if not create and not base.exists() and not base.is_symlink():
            return None
        directory(base, create)
    return base / (digest(str(root)) + ".json")


def load(path):
    if path is None or (not path.exists() and not path.is_symlink()):
        return {"mode": "conversation", "sessions": []}
    state = read(path)
    require(isinstance(state, dict) and set(state) in (
                {"mode", "sessions"}, {"mode", "sessions", "restore"})
            and state["mode"] in MODES and isinstance(state["sessions"], list)
            and len(state["sessions"]) <= 128
            and all(isinstance(s, str) and re.fullmatch("[a-f0-9]{64}", s)
                    for s in state["sessions"])
            and (state["mode"] == "conversation" or not state["sessions"]),
            "invalid activation settings")
    if "restore" in state:
        prior = state["restore"]
        require(state["mode"] == "explicit" and isinstance(prior, dict)
                and set(prior) == {"mode", "session"}
                and prior["mode"] in ("conversation", "project")
                and (prior["session"] is None or
                     (prior["mode"] == "conversation" and isinstance(prior["session"], str)
                      and re.fullmatch("[a-f0-9]{64}", prior["session"]))),
                "invalid activation restore point")
    return state


def read_flag(chat):
    if not chat.exists() and not chat.is_symlink():
        return None
    flag = read(chat)
    require(isinstance(flag, str) and re.fullmatch("pause|skip|used-[a-f0-9]{64}", flag),
            "invalid chat control")
    return flag


def resume_message(state, key):
    if state["mode"] == "conversation" and key not in state["sessions"]:
        return ("Pause and skip cleared. Rigger is idle here. Do not revive work "
                "without a fresh direct request.")
    return (f"Pause and skip cleared. Keep {state['mode'].title()} mode. "
            "Only for a suspended assignment in this checkout, recheck changes, "
            "evidence, permissions and open gates. No new action is authorized.")


def toggle(root, action, key=None):
    """Remember the previous mode, never rearm other conversations."""
    path = state_path(root, True)
    with exclusive(path.parent, wait=True):
        state = load(path)
        chat = path.with_name("chat-" + key) if key and action == "on" else None
        flag = read_flag(chat) if chat else None
        previous = state
        if action == "off" and state["mode"] != "explicit":
            prior = {"mode": state["mode"], "session": key if key in state["sessions"] else None}
            state = {"mode": "explicit", "sessions": [], "restore": prior}
        elif action == "on" and state["mode"] == "explicit":
            prior = state.get("restore", {"mode": "conversation", "session": None})
            sessions = [key] if key and prior["session"] == key else []
            state = {"mode": prior["mode"], "sessions": sessions}
        if flag:
            chat.unlink()
        if state is not previous:
            try:
                atomic(path, json.dumps(state).encode())
            except OSError:
                if flag:
                    atomic(chat, json.dumps(flag).encode())
                raise
        return state


def update(root, mode=None, session=None):
    path = state_path(root, True)
    with exclusive(path.parent, wait=True):
        state = load(path)
        if mode is not None and (state["mode"] != mode or "restore" in state):
            state = {"mode": mode, "sessions": []}
        elif session and state["mode"] == "conversation" and session not in state["sessions"]:
            state["sessions"] = state["sessions"][-127:] + [session]
        else:
            return state
        atomic(path, json.dumps(state).encode())
        return state


def chat_control(value, match):
    # Only complete requests, never a phrase inside another task or a run ID.
    body = value[match.end():].strip() if match else value
    phrase = body.casefold().removeprefix("please ").rstrip(".!").strip()
    if match and phrase in TEMPORARY | {"off", "on"}:
        return phrase
    if phrase == "do this without rigger" or phrase.startswith("do this without rigger:"):
        return "bypass"
    return PHRASES.get(phrase)


def chat_override(root, key, action, event_id):
    """Temporary controls follow the client and chat, even across checkout changes."""
    path = state_path(root, action in TEMPORARY)
    if path is None:
        return None
    chat = path.with_name("chat-" + key)
    if action not in TEMPORARY and not chat.exists() and not chat.is_symlink():
        return None
    with exclusive(path.parent, wait=True):
        flag = read_flag(chat)
        if action == "resume":
            state = load(path)
            chat.unlink(missing_ok=True)
            return resume_message(state, key)
        if action == "pause":
            atomic(chat, b'"pause"')
            return ("Acknowledge once with Rigger · Paused. Tell the user to say "
                    "Resume Rigger when ready. Preserve the assignment and stop.")
        if action == "skip":
            if flag == "pause":
                return "Already paused. Stay paused until Resume Rigger."
            atomic(chat, b'"skip"')
            return "Confirm once that the next request will bypass Rigger. Stop."
        if flag == "pause":
            return BYPASS + " Stay paused until Resume Rigger."
        # Multiple registrations can deliver one prompt more than once.
        used = "used-" + digest(event_id) if text(event_id) else None
        if flag == "skip" and used:
            atomic(chat, json.dumps(used).encode())
            return BYPASS
        if used and flag == used:
            return BYPASS
        chat.unlink(missing_ok=True)
        return BYPASS if flag == "skip" else None


def context(message):
    return {"hookSpecificOutput": {"hookEventName": EVENT, "additionalContext": message}}


def prompt(client, event):
    if not isinstance(event, dict) or event.get("hook_event_name") != EVENT:
        return {}
    value = event.get("prompt")
    if not text(value):
        return {}
    value = value.strip()
    match = re.match(PREFIX[client] + r"(?=\s|$)", value)
    action = chat_control(value, match)
    if match:
        args = value[match.end():].split(maxsplit=1)
        if args == ["activation", "probe"]:
            return context(f"Rigger prompt reminder observed for {client} on this probe.")
        if not args or (len(args) == 1 and args[0].lower() in CONTROLS):
            return {}
        if args[0].lower() in {"activation", "notices", "reviews", "mode"} or (
                args[0].lower() in {"update", "upgrade"} and args[1].startswith("--")):
            return {}
    root = scope(event.get("cwd"))
    sid = event.get("session_id")
    key = digest(client + ":" + sid) if text(sid) else None
    if action == "on":
        state = toggle(root, action, key)
        reminder = resume_message(state, key) if key else (
            "Lift the pause or pending skip in chat only. Do not start work.")
        return context(f"Rigger is on for this project ({state['mode'].title()} mode). {reminder}")
    if action == "off":
        toggle(root, action, key)
        return context("Automatic Rigger activation is off for this project (Explicit mode). "
                       "Confirm once. Do not start work or change hooks.")
    if action in TEMPORARY and not key:
        return context(f"Honor Rigger {action} in this chat only using conversation context. "
                       "No session ID, so no saved override. Do not start work.")
    if key:
        event_id = event.get("prompt_id" if client == "claude" else "turn_id")
        message = chat_override(root, key, action, event_id)
        if message:
            return context(message)
    if action == "bypass":
        return context(BYPASS)
    path = state_path(root, False)
    state = load(path)
    if match and key and state["mode"] == "conversation" and key not in state["sessions"]:
        state = update(root, session=key)
    mode = state["mode"]
    if match:
        return context(f"Rigger {mode.title()} mode. {guidance(client)}")
    if mode == "explicit":
        return context("Rigger Explicit mode. Do not continue Rigger from prior turns. "
                       "Use it only on a direct user request this turn.")
    if mode == "project":
        return context(project_reminder(client))
    if key in state["sessions"]:
        return context("Rigger Conversation mode. Only for replies related to an existing "
                       "Rigger assignment in this chat. Otherwise leave Rigger idle. " + guidance(client))
    if path is not None and path.exists():
        return context("Rigger idle. Ignore previous activation reminders. Do not resume "
                       "past work without a fresh direct Rigger request.")
    return {}


def config(client, script=None):
    require(os.name == "posix", "automatic hook preview requires a POSIX shell")
    command = shlex.join([sys.executable, "-I", "-B", str(script or Path(__file__).absolute()),
                          "hook", client])
    hook = {"type": "command", "command": command, "timeout": 5}
    if client == "cursor":
        return {"version": 1, "hooks": {"sessionStart": [{"command": command, "timeout": 5}]}}
    return {"hooks": {EVENT: [{"hooks": [hook]}]}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status")
    commands.add_parser("off")
    commands.add_parser("on")
    commands.add_parser("set").add_argument("mode", choices=MODES)
    commands.add_parser("hook").add_argument("client", choices=CLIENTS)
    commands.add_parser("config").add_argument("client", choices=CLIENTS)
    args = parser.parse_args()
    try:
        if args.action == "hook":
            event = json.load(sys.stdin)
            result = cursor_session(event) if args.client == "cursor" else prompt(args.client, event)
        elif args.action == "config":
            result = config(args.client)
        else:
            root = scope(os.getcwd())
            if args.action in ("on", "off"):
                state = toggle(root, args.action)
            elif args.action == "set":
                state = update(root, mode=args.mode)
            else:
                state = load(state_path(root, False))
            result = {"mode": state["mode"], "scope": str(root)}
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        if args.action != "hook":
            parser.error(str(exc))
        if args.client == "cursor":
            print("{}")
            return
        result = context("Rigger activation unavailable. Do not infer a project default "
                         "or resume automatically. Report the gap for Rigger work.")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
