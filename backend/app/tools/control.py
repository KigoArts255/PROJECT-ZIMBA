"""Assistant control tools: mute and unmute spoken replies."""
from __future__ import annotations

from typing import Dict

from pydantic import Field

from app.security.permissions import PermissionLevel
from app.tools.base import StrictModel, Tool, ToolContext, ToolResult


class SetMutedArgs(StrictModel):
    muted: bool = Field(description="True to stop voice replies, False to turn them back on.")


def set_voice_muted(args: SetMutedArgs, ctx: ToolContext) -> ToolResult:
    if ctx.voice is None:
        return ToolResult(False, "Voice is not running on this system, so there is nothing to mute.")
    ctx.voice.set_muted(args.muted)
    if args.muted:
        return ToolResult(True, "Voice replies are muted. Say or type 'unmute' to turn them back on.", {"muted": True})
    return ToolResult(True, "Voice replies are on again.", {"muted": False})


def build_control_tools() -> Dict[str, Tool]:
    tools = [
        Tool(
            "set_voice_muted",
            "Mute or unmute ZIMBA's spoken replies (mute stops all voice responses).",
            PermissionLevel.LOW, SetMutedArgs, set_voice_muted,
        )
    ]
    return {t.name: t for t in tools}
