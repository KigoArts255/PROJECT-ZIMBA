"""Offline intent matcher. Speaks the same JSON protocol as an LLM, so the
orchestrator and tool manager treat it exactly like any other provider."""
from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional, Sequence

from app.ai.base import AIProvider, Messages

OFFLINE_REPLY = (
    "I'm in offline mode, so I only handle built-in commands. "
    "Say \"what can you do\" to see them, or set AI_PROVIDER to enable open conversation."
)
HELP_REPLY = (
    "I can open applications, report CPU, memory, disk and battery, tell the time, "
    "search and read files in your safe folders, create folders and files, set reminders, "
    "remember things you ask me to, and delete a file after you confirm."
)
WAKE = re.compile(r"^\s*(?:hey\s+)?zimba\b[\s,.:;!-]*", re.I)
UNIT_MINUTES = {"minute": 1, "min": 1, "hour": 60, "hr": 60, "day": 1440}


def _clean(value: str) -> str:
    value = value.strip().strip("\"'`").strip()
    return re.sub(r"^the\s+", "", value, flags=re.I)


def _reply(text: str) -> str:
    return json.dumps({"reply": text, "tool_call": None})


def _call(name: str, arguments: Dict[str, Any], note: str = "") -> str:
    return json.dumps({"reply": note, "tool_call": {"name": name, "arguments": arguments}})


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
            return _reply("Yes?")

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
        m = re.match(r"^(?:create|make) (?:a )?(?:new )?folder (?:called |named )?(.+)$", text, re.I)
        if m:
            return _call("create_folder", {"path": _clean(m.group(1))})
        m = re.match(r"^delete(?: the)?(?: file)? (.+)$", text, re.I)
        if m:
            return _call("delete_file", {"path": _clean(m.group(1))})
        m = re.match(r"^read(?: the)?(?: file)? (.+)$", text, re.I)
        if m:
            return _call("read_file", {"path": _clean(m.group(1))})
        m = re.match(r"^(?:search|find|look)(?: for)? (?:files? )?(?:named |called )?(.+)$", text, re.I)
        if m and not re.match(r"^(?:look )(?!for)", low):
            return _call("search_files", {"query": _clean(m.group(1))})
        if re.search(r"\b(cpu|ram|disk|battery|performing|performance)\b", low) or re.search(r"\bsystem (?:status|info|information)\b", low):
            return _call("get_system_information", {})
        m = re.match(r"^(?:open|launch|start) (.+)$", text, re.I)
        if m:
            return _call("open_application", {"name": _clean(m.group(1))})
        return _reply(self._general_reply)
