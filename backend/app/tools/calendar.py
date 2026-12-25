"""Local calendar events: add an event and review upcoming events."""
from __future__ import annotations

import datetime as dt
import re
from typing import Dict, Optional, Tuple

from pydantic import Field

from app.security.permissions import PermissionLevel
from app.tools.base import StrictModel, Tool, ToolContext, ToolResult


class AddEventArgs(StrictModel):
    title: str = Field(min_length=1, max_length=200)
    date: Optional[str] = Field(default=None, max_length=20)   # YYYY-MM-DD
    time: Optional[str] = Field(default=None, max_length=12)   # HH:MM (24 hour) or h:mm am/pm
    duration_minutes: int = Field(default=60, ge=5, le=1440)


class ListEventsArgs(StrictModel):
    days: int = Field(default=7, ge=1, le=365)
    limit: int = Field(default=20, ge=1, le=100)


def parse_time(raw: str) -> dt.time:
    text = " ".join(str(raw).strip().lower().split())
    match = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$", text)
    if not match:
        raise ValueError("Time must look like 17:00 or 5:30pm.")
    hour = int(match.group(1))
    minute = int(match.group(2) or "0")
    meridiem = match.group(3)
    if minute > 59:
        raise ValueError("Minutes must be between 00 and 59.")
    if meridiem:
        if not 1 <= hour <= 12:
            raise ValueError("A 12-hour time must be between 1 and 12.")
        hour = hour % 12 + (12 if meridiem == "pm" else 0)
    elif not 0 <= hour <= 23:
        raise ValueError("A 24-hour time must be between 00:00 and 23:59.")
    return dt.time(hour, minute)


def parse_date(raw: str) -> dt.date:
    try:
        return dt.date.fromisoformat(str(raw).strip())
    except ValueError as exc:
        raise ValueError("Date must look like 2026-12-31.") from exc


def add_calendar_event(args: AddEventArgs, ctx: ToolContext) -> ToolResult:
    now = dt.datetime.fromtimestamp(ctx.clock()).astimezone()
    try:
        parsed_time = parse_time(args.time) if args.time else dt.time(9, 0)
        if args.date:
            day = parse_date(args.date)
        elif args.time:
            day = now.date()
            if dt.datetime.combine(day, parsed_time).replace(tzinfo=now.tzinfo) <= now:
                day = day + dt.timedelta(days=1)
        else:
            return ToolResult(False, "Tell me the date or time, for example 'add event meeting tomorrow at 5pm'.")
    except ValueError as exc:
        return ToolResult(False, str(exc))
    start = dt.datetime.combine(day, parsed_time).replace(tzinfo=now.tzinfo)
    event_id = ctx.store.add_event(args.title, start.timestamp(), args.duration_minutes)
    when = start.strftime("%A, %d %B %Y at %H:%M")
    return ToolResult(
        True,
        f"Added '{args.title}' on {when} for {args.duration_minutes} minutes.",
        {"id": event_id, "title": args.title, "start_at": start.timestamp(), "duration_minutes": args.duration_minutes},
    )


def list_upcoming_events(args: ListEventsArgs, ctx: ToolContext) -> ToolResult:
    now = ctx.clock()
    events = ctx.store.list_events(now, now + args.days * 86400, args.limit)
    if not events:
        return ToolResult(True, f"No upcoming events in the next {args.days} day(s).", {"events": []})
    lines = []
    for event in events:
        when = dt.datetime.fromtimestamp(event["start_at"]).astimezone().strftime("%a %d %b, %H:%M")
        lines.append(f"- {when} — {event['title']} ({event['duration_minutes']} min)")
    return ToolResult(
        True,
        f"Upcoming events in the next {args.days} day(s):\n" + "\n".join(lines),
        {"events": events},
    )


def build_calendar_tools() -> Dict[str, Tool]:
    L = PermissionLevel
    tools = [
        Tool("add_calendar_event", "Add an event to the local calendar.", L.LOW, AddEventArgs, add_calendar_event),
        Tool("list_upcoming_events", "List upcoming calendar events.", L.READ_ONLY, ListEventsArgs, list_upcoming_events),
    ]
    return {t.name: t for t in tools}
