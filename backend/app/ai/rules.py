"""Offline intent matcher. Speaks the same JSON protocol as an LLM, so the
orchestrator and tool manager treat it exactly like any other provider."""
from __future__ import annotations

import datetime as dt
import json
import re
from typing import Any, Dict, Optional, Sequence

from app.ai.base import AIProvider, Messages

OFFLINE_REPLY = (
    "I'm in offline mode, so I only handle built-in commands. "
    "Say \"what can you do\" to see them, or set AI_PROVIDER to enable open conversation."
)
HELP_REPLY = (
    "I can open and close applications, open Windows settings and websites, search the web, "
    "report CPU, memory, disk and battery, tell the time, search, list, read, create, move, copy, "
    "rename, organize and delete files in your safe folders, set reminders and calendar events, "
    "draft emails for you to review, remember things you ask me to, run PowerShell or Command "
    "Prompt commands after you confirm, and mute or unmute my voice."
)
WAKE = re.compile(r"^\s*(?:hey\s+)?zimba\b[\s,.:;!-]*", re.I)
UNIT_MINUTES = {"minute": 1, "min": 1, "hour": 60, "hr": 60, "day": 1440}
URL_LIKE = re.compile(
    r"^(?:https?://)?[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?::\d+)?(?:/\S*)?$"
)
MUTE_WORDS = {
    "mute", "mute yourself", "mute voice", "be quiet", "silence", "stop talking",
    "voice off", "turn off voice", "turn voice off",
}
UNMUTE_WORDS = {
    "unmute", "unmute yourself", "unmute voice", "voice on", "turn on voice",
    "turn voice on", "speak again", "start talking",
}
EVENT_WORDS = r"(?:event|meeting|appointment)"
TIME_RE = re.compile(r"\bat\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\b", re.I)
ISO_DATE_RE = re.compile(r"\b(?:on\s+)?(\d{4}-\d{2}-\d{2})\b", re.I)
REL_DAY_RE = re.compile(r"\b(?:on\s+)?(today|tomorrow)\b", re.I)


def _clean(value: str) -> str:
    value = value.strip().strip("\"'`").strip()
    return re.sub(r"^the\s+", "", value, flags=re.I)


def _reply(text: str) -> str:
    return json.dumps({"reply": text, "tool_call": None})


def _call(name: str, arguments: Dict[str, Any], note: str = "") -> str:
    return json.dumps({"reply": note, "tool_call": {"name": name, "arguments": arguments}})


def _shell_kind(raw: str) -> str:
    return "powershell" if "powershell" in raw.lower() else "cmd"


def _extract_when(text: str) -> tuple:
    """Pull a date and time out of an event phrase; return (title, date, time)."""
    title = text
    time_value: Optional[str] = None
    date_value: Optional[str] = None
    match = TIME_RE.search(title)
    if match:
        time_value = " ".join(match.group(1).split())
        title = title[: match.start()] + " " + title[match.end():]
    match = ISO_DATE_RE.search(title)
    if match:
        date_value = match.group(1)
        title = title[: match.start()] + " " + title[match.end():]
    else:
        match = REL_DAY_RE.search(title)
        if match:
            today = dt.date.today()
            date_value = (today + dt.timedelta(days=1 if match.group(1).lower() == "tomorrow" else 0)).isoformat()
            title = title[: match.start()] + " " + title[match.end():]
    title = " ".join(title.replace(",", " ").split()).strip(" .-")
    return title, date_value, time_value


class RuleProvider(AIProvider):
    name = "offline"

    def __init__(self, general_reply: str = OFFLINE_REPLY):
        self._general_reply = general_reply

    def generate_response(self, messages: Messages, tools: Optional[Sequence[Dict[str, Any]]] = None) -> str:
        if messages and messages[-1]["role"] == "tool":
            return self._summarise_tool_result(messages[-1]["content"])
        text = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        return self._match(text)

    @staticmethod
    def _summarise_tool_result(content: str) -> str:
        _, _, body = content.partition("\n")
        try:
            return _reply(str(json.loads(body).get("message", "Done.")))
        except ValueError:
            return _reply("Done.")

    def _match(self, raw: str) -> str:
        text = WAKE.sub("", raw)
        text = re.sub(r"\s+", " ", text).strip()
        text = re.sub(r"^please\s+", "", text, flags=re.I)
        text = re.sub(r"[.!?]+$", "", text).strip()
        low = text.lower()
        if not text:
            return _reply("Welcome Sir")

        # --- voice control ---------------------------------------------------
        if low in MUTE_WORDS:
            return _call("set_voice_muted", {"muted": True})
        if low in UNMUTE_WORDS:
            return _call("set_voice_muted", {"muted": False})

        # --- reminders, memories, help --------------------------------------
        m = re.match(r"^remind me (?:in|after) (\d{1,6}) ?(minutes?|mins?|hours?|hrs?|days?) (?:to|that|about) (.+)$", text, re.I)
        if m:
            unit = re.sub(r"s$", "", m.group(2).lower())
            minutes = int(m.group(1)) * UNIT_MINUTES.get(unit, 1)
            return _call("set_reminder", {"message": m.group(3), "minutes": minutes})
        if re.match(r"^what do you (?:remember|know about me)", low) or low in ("list memories", "show memories"):
            return _call("list_memories", {})
        m = re.match(r"^forget memory #?(\d+)$", text, re.I)
        if m:
            return _call("forget_memory", {"id": int(m.group(1))})
        m = re.match(r"^remember(?: that)? (.+)$", text, re.I)
        if m:
            return _call("remember", {"text": m.group(1)})
        if re.match(r"^(?:what can you do|help|what are your commands)$", low):
            return _reply(HELP_REPLY)
        if low in ("list applications", "which applications can you open", "what apps can you open"):
            return _call("list_applications", {})
        if re.match(r"^(?:what(?:'s| is)(?: the)?|tell me the|current)? ?(?:current )?(?:time|date)(?: now| today)?$", low) or re.match(
            r"^what time is it(?: now)?$", low
        ):
            return _call("get_time", {})

        # --- calendar --------------------------------------------------------
        m = re.match(
            rf"^(?:add|create|schedule|set up|put)\s+(?:a\s+|an\s+|the\s+)?(?:calendar\s+)?{EVENT_WORDS}\s*"
            r"(?:called\s+|named\s+|titled\s+|for\s+|about\s+)?(.+)$",
            text, re.I,
        )
        if m:
            title, date_value, time_value = _extract_when(m.group(1))
            if not title:
                return _reply("What should I call the event?")
            args: Dict[str, Any] = {"title": title}
            if date_value:
                args["date"] = date_value
            if time_value:
                args["time"] = time_value
            return _call("add_calendar_event", args)
        m = re.match(
            r"^(?:list|show|what are|what's|whats|what is)\s+(?:my\s+|on\s+my\s+)?(?:upcoming\s+)?(?:calendar\s+)?"
            r"(?:events?|calendar|schedule)(?:\s+(?:for\s+)?the next\s+(\d+)\s+days?)?$",
            low,
        )
        if m:
            args = {}
            if m.group(1):
                args["days"] = max(1, min(365, int(m.group(1))))
            return _call("list_upcoming_events", args)
        if low in ("upcoming events", "my events", "my calendar", "what's on my calendar", "whats on my calendar"):
            return _call("list_upcoming_events", {})

        # --- email draft -----------------------------------------------------
        m = re.match(
            r"^(?:(?:draft|compose|write|send)\s+(?:an?\s+)?(?:email|mail)|email)\s+(?:to\s+)?(\S+@\S+)(.*)$",
            text, re.I,
        )
        if not m:
            m = re.match(r"^(?:draft|compose|write)\s+(?:an?\s+)?(?:email|mail)\s+to\s+(\S+)(.*)$", text, re.I)
        if m:
            to, rest = m.group(1), m.group(2) or ""
            subject = ""
            body = ""
            saying = re.search(r"\b(?:saying|body|message)\s+(.+)$", rest, re.I)
            if saying:
                body = saying.group(1).strip()
                rest = rest[: saying.start()]
            subj = re.search(r"\bsubject\s+(.+)$", rest, re.I)
            if subj:
                subject = subj.group(1).strip()
            else:
                about = re.search(r"\babout\s+(.+)$", rest, re.I)
                if about:
                    subject = about.group(1).strip()
            if not body:
                body = f"Hello,\n\n{subject}" if subject else "Hello,"
            return _call("draft_email", {"to": to, "subject": subject, "body": body})

        # --- web search / web pages -----------------------------------------
        m = re.match(
            r"^(?:search|look up|find|google)(?: on)?\s+(?:the\s+)?(?:web|internet|online)(?:\s+for)?\s+(.+)$",
            text, re.I,
        )
        if not m:
            m = re.match(r"^(?:google|search the web for|search online for|look up online)\s+(.+)$", text, re.I)
        if not m:
            m = re.match(r"^look up (.+?) online$", text, re.I)
        if m:
            return _call("web_search", {"query": _clean(m.group(1))})

        # --- Windows settings ------------------------------------------------
        m = re.match(
            r"^(?:open|go to|show|launch)\s+(?:the\s+)?(?:windows\s+)?settings?(?:\s+(?:page\s+)?(?:for|of))?\s*(.*)$",
            low,
        )
        if m:
            return _call("open_windows_setting", {"setting": _clean(m.group(1)) or "home"})
        m = re.match(r"^(?:open|go to|show|launch)\s+(?:the\s+)?(.+?)\s+settings?(?:\s+page)?$", low)
        if m:
            return _call("open_windows_setting", {"setting": _clean(m.group(1))})

        # --- level 3 shell ---------------------------------------------------
        m = re.match(
            r"^(?:run|execute)\s+(?:this\s+|a\s+|the\s+)?(powershell|cmd|command prompt|command)"
            r"(?:\s+(?:command|prompt))?\s*[:\-]?\s+(.+)$",
            text, re.I,
        )
        if m:
            return _call("run_shell", {"shell": _shell_kind(m.group(1)), "command": m.group(2).strip()})
        m = re.match(
            r"^(?:run|execute)\s+(.+?)\s+(?:in|using|with)\s+(powershell|cmd|command prompt)$",
            text, re.I,
        )
        if m:
            return _call("run_shell", {"shell": _shell_kind(m.group(2)), "command": m.group(1).strip()})

        # --- running apps / close an app ------------------------------------
        if low in (
            "list running apps", "list running applications", "what apps are running",
            "which apps are running", "which applications are running", "running applications",
            "running apps",
        ):
            return _call("list_running_apps", {})
        m = re.match(r"^(?:close|quit|exit)\s+(?:the\s+)?(?:app(?:lication)?|program|window)?\s*(.+)$", text, re.I)
        if not m:
            m = re.match(r"^stop\s+(?:the\s+)?(?:app|application|program)\s+(.+)$", text, re.I)
        if m:
            return _call("close_application", {"name": _clean(m.group(1))})

        # --- files and folders ----------------------------------------------
        m = re.match(r"^(?:create|make) (?:a )?(?:new )?folder (?:called |named )?(.+)$", text, re.I)
        if m:
            return _call("create_folder", {"path": _clean(m.group(1))})
        m = re.match(
            r"^(?:create|make)\s+(?:a\s+|an\s+)?(?:new\s+)?file\s+(?:called\s+|named\s+)?(.+?)(?:\s+with\s+(?:content|text)\s+(.+))?$",
            text, re.I,
        )
        if m:
            args = {"path": _clean(m.group(1))}
            if m.group(2):
                args["content"] = m.group(2)
            return _call("create_file", args)
        m = re.match(r"^(?:list|show)(?: me)?\s+(?:the\s+)?(?:files|contents|directory)(?:\s+(?:in|of|inside)\s+(?:the\s+)?(?:folder\s+|directory\s+)?(.+))?$", text, re.I)
        if m:
            return _call("list_directory", {"path": _clean(m.group(1))} if m.group(1) else {})
        m = re.match(r"^move\s+(?:the\s+)?(?:file\s+|folder\s+)?(.+?)\s+to\s+(.+)$", text, re.I)
        if m:
            return _call("move_path", {"source": _clean(m.group(1)), "destination": _clean(m.group(2))})
        m = re.match(r"^copy\s+(?:the\s+)?(?:file\s+|folder\s+)?(.+?)\s+to\s+(.+)$", text, re.I)
        if m:
            return _call("copy_path", {"source": _clean(m.group(1)), "destination": _clean(m.group(2))})
        m = re.match(r"^rename\s+(?:the\s+)?(?:file\s+|folder\s+)?(.+?)\s+to\s+(.+)$", text, re.I)
        if m:
            return _call("rename_path", {"path": _clean(m.group(1)), "new_name": _clean(m.group(2))})
        if re.match(r"^(?:organize|sort|tidy)\b", low):
            rest = re.sub(
                r"^(?:organize|sort|tidy)\s*(?:up\s*)?(?:the\s+)?(?:files?\s+(?:in|of)\s+)?(?:folder\s+|directory\s+)?",
                "", text, flags=re.I,
            ).strip()
            rest = _clean(rest)
            if not rest or rest.lower() in (
                "this folder", "the folder", "folder", "this directory", "directory",
                "my files", "files", "it", "them",
            ):
                return _call("organize_folder", {})
            return _call("organize_folder", {"path": rest})
        m = re.match(r"^delete(?: the)?(?: file)? (.+)$", text, re.I)
        if m:
            return _call("delete_file", {"path": _clean(m.group(1))})
        m = re.match(r"^read(?: the)?(?: file)? (.+)$", text, re.I)
        if m:
            return _call("read_file", {"path": _clean(m.group(1))})
        m = re.match(r"^(?:search|find|look)(?: for)? (?:files? )?(?:named |called )?(.+)$", text, re.I)
        if m and not re.match(r"^(?:look )(?!for)", low):
            return _call("search_files", {"query": _clean(m.group(1))})

        # --- open websites and applications ---------------------------------
        m = re.match(
            r"^(?:open|see|show)\s+(?:the\s+)?(?:website|webpage|web page|site|link)(?:\s+for)?\s+(.+)$",
            text, re.I,
        )
        if m:
            return _call("open_website", {"url": _clean(m.group(1))})
        m = re.match(r"^(?:open|visit|browse|go to)\s+(.+?)(?:\s+in (?:the )?browser)?$", text, re.I)
        if m and URL_LIKE.match(_clean(m.group(1))):
            return _call("open_website", {"url": _clean(m.group(1))})
        m = re.match(r"^(?:open|go to|visit)\s+(.+?)\s+in\s+(?:the\s+)?browser$", text, re.I)
        if m:
            return _call("open_website", {"url": _clean(m.group(1))})

        if re.search(r"\b(cpu|ram|disk|battery|performing|performance)\b", low) or re.search(r"\bsystem (?:status|info|information)\b", low):
            return _call("get_system_information", {})
        m = re.match(r"^(?:open|launch|start) (.+)$", text, re.I)
        if m:
            return _call("open_application", {"name": _clean(m.group(1))})
        return _reply(self._general_reply)
