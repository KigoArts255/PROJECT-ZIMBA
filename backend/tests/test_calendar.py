import dataclasses
import datetime as dt

import pytest

from app.tools import calendar as cal


def set_clock(manager, when):
    manager.ctx = dataclasses.replace(manager.ctx, clock=lambda: when.timestamp())


@pytest.mark.parametrize("raw,hour,minute", [
    ("17:00", 17, 0),
    ("9", 9, 0),
    ("5pm", 17, 0),
    ("5:30 pm", 17, 30),
    ("12am", 0, 0),
    ("12pm", 12, 0),
    ("12:05am", 0, 5),
])
def test_parse_time_accepts_common_forms(raw, hour, minute):
    assert cal.parse_time(raw) == dt.time(hour, minute)


@pytest.mark.parametrize("raw", ["", "noon", "25:00", "13pm", "0pm", "10:60", "5:30:00pm", "abc"])
def test_parse_time_rejects_bad_values(raw):
    with pytest.raises(ValueError):
        cal.parse_time(raw)


def test_parse_date_requires_iso_format():
    assert cal.parse_date("2026-12-31") == dt.date(2026, 12, 31)
    for bad in ("31/12/2026", "2026-13-01", "tomorrow", ""):
        with pytest.raises(ValueError):
            cal.parse_date(bad)


def test_add_event_with_date_and_time_then_list(manager):
    tz = dt.datetime.now().astimezone().tzinfo
    set_clock(manager, dt.datetime(2030, 1, 10, 8, 0, tzinfo=tz))
    out = manager.execute(
        "add_calendar_event",
        {"title": "Team meeting", "date": "2030-01-10", "time": "5:30pm", "duration_minutes": 45},
    )
    assert out.status == "ok" and out.level == 1
    expected = dt.datetime(2030, 1, 10, 17, 30, tzinfo=tz).timestamp()
    assert abs(out.data["start_at"] - expected) < 1
    assert "Team meeting" in out.message and "17:30" in out.message and "45 minutes" in out.message

    listed = manager.execute("list_upcoming_events", {"days": 7})
    assert listed.status == "ok" and listed.level == 0
    assert [e["title"] for e in listed.data["events"]] == ["Team meeting"]
    assert "Team meeting" in listed.message

    set_clock(manager, dt.datetime(2030, 1, 12, 8, 0, tzinfo=tz))
    past = manager.execute("list_upcoming_events", {"days": 7})
    assert past.data["events"] == [] and "No upcoming events" in past.message


def test_add_event_time_only_in_the_past_rolls_to_tomorrow(manager):
    tz = dt.datetime.now().astimezone().tzinfo
    set_clock(manager, dt.datetime(2030, 1, 10, 18, 0, tzinfo=tz))
    out = manager.execute("add_calendar_event", {"title": "Standup", "time": "09:00"})
    assert out.status == "ok"
    start = dt.datetime.fromtimestamp(out.data["start_at"], tz=tz)
    assert (start.year, start.month, start.day, start.hour) == (2030, 1, 11, 9)


def test_add_event_with_date_only_defaults_to_nine(manager):
    tz = dt.datetime.now().astimezone().tzinfo
    set_clock(manager, dt.datetime(2030, 1, 10, 8, 0, tzinfo=tz))
    out = manager.execute("add_calendar_event", {"title": "Holiday", "date": "2030-01-12"})
    start = dt.datetime.fromtimestamp(out.data["start_at"], tz=tz)
    assert (start.day, start.hour, start.minute) == (12, 9, 0)


def test_add_event_needs_a_date_or_time_and_valid_values(manager):
    missing = manager.execute("add_calendar_event", {"title": "Someday"})
    assert missing.status == "failed" and "date or time" in missing.message
    bad_date = manager.execute("add_calendar_event", {"title": "X", "date": "10/01/2030"})
    assert bad_date.status == "failed" and "Date must look like" in bad_date.message
    bad_time = manager.execute("add_calendar_event", {"title": "X", "time": "noon"})
    assert bad_time.status == "failed" and "Time must look like" in bad_time.message


def test_list_upcoming_events_empty_message(manager):
    out = manager.execute("list_upcoming_events", {})
    assert out.status == "ok" and out.data["events"] == []
    assert "No upcoming events" in out.message
