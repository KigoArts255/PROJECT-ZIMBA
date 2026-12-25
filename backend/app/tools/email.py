"""Communication assistance: open a ready-to-edit draft in the user's email app. Never sends."""
from __future__ import annotations

import re
import urllib.parse
from typing import Dict

from pydantic import Field

from app.security.permissions import PermissionLevel
from app.tools import windows as _windows
from app.tools.base import StrictModel, Tool, ToolContext, ToolResult

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class DraftEmailArgs(StrictModel):
    to: str = Field(min_length=3, max_length=254)
    subject: str = Field(default="", max_length=200)
    body: str = Field(min_length=1, max_length=5000)


def draft_email(args: DraftEmailArgs, _ctx: ToolContext) -> ToolResult:
    if not EMAIL_RE.match(args.to):
        return ToolResult(False, "That doesn't look like an email address. Use something like name@example.com.")
    if any(ch in args.subject for ch in "\r\n") or any(ch in args.to for ch in "\r\n"):
        return ToolResult(False, "The email address and subject must be on one line.")
    query = urllib.parse.urlencode(
        {"subject": args.subject, "body": args.body}, quote_via=urllib.parse.quote
    )
    mailto = f"mailto:{urllib.parse.quote(args.to, safe='@')}?{query}"
    try:
        _windows._open_uri(mailto)
    except OSError as exc:
        return ToolResult(False, f"I couldn't open your email app ({exc.__class__.__name__}).")
    subject_note = f" with subject '{args.subject}'" if args.subject else ""
    return ToolResult(
        True,
        f"Opened a draft email to {args.to}{subject_note} in your email app. Nothing was sent automatically.",
        {"to": args.to, "subject": args.subject},
    )


def build_email_tools() -> Dict[str, Tool]:
    tools = [
        Tool(
            "draft_email",
            "Open a draft email in the default email app for the user to review and send themselves.",
            PermissionLevel.LOW, DraftEmailArgs, draft_email,
        )
    ]
    return {t.name: t for t in tools}
