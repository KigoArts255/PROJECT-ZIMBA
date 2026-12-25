import pytest

from app.tools import email as email_mod
from app.tools import windows as windows_mod


class FakeVoice:
    def __init__(self):
        self.muted = None
        self.calls = []

    def set_muted(self, muted):
        self.muted = muted
        self.calls.append(muted)


@pytest.fixture
def opened(monkeypatch):
    seen = []
    monkeypatch.setattr(windows_mod, "_open_uri", seen.append)
    return seen


# --- Windows settings -------------------------------------------------------
@pytest.mark.parametrize("asked,uri", [
    ("Bluetooth settings", "ms-settings:bluetooth"),
    ("bluetooth", "ms-settings:bluetooth"),
    ("Wifi settings", "ms-settings:network-wifi"),
    ("wi-fi", "ms-settings:network-wifi"),
    ("Display", "ms-settings:display"),
    ("screen", "ms-settings:display"),
    ("Volume settings", "ms-settings:sound"),
    ("battery saver", "ms-settings:batterysaver"),
    ("Windows Update settings", "ms-settings:windowsupdate"),
    ("default apps", "ms-settings:defaultapps"),
    ("personalisation", "ms-settings:personalization"),
    ("home", "ms-settings:"),
])
def test_open_windows_setting_uses_allowlisted_uri(manager, opened, asked, uri):
    out = manager.execute("open_windows_setting", {"setting": asked})
    assert out.status == "ok" and out.level == 1
    assert out.data["uri"] == uri
    assert opened == [uri]


def test_unknown_windows_setting_is_refused(manager, opened):
    out = manager.execute("open_windows_setting", {"setting": "format disk"})
    assert out.status == "failed" and opened == []
    assert "I can open:" in out.message


def test_open_windows_setting_off_windows(manager, opened, monkeypatch):
    monkeypatch.setattr(windows_mod.os, "name", "posix")
    out = manager.execute("open_windows_setting", {"setting": "display"})
    assert out.status == "failed" and "only available on Windows" in out.message and opened == []


# --- website shortcuts ------------------------------------------------------
@pytest.mark.parametrize("asked,expected", [
    ("example.com", "https://example.com/"),
    ("https://example.com/path?q=1#frag", "https://example.com/path?q=1"),
    ("http://example.org", "http://example.org/"),
    ("example.com:8080/a", "https://example.com:8080/a"),
])
def test_open_website_normalises_http_links(manager, opened, asked, expected):
    out = manager.execute("open_website", {"url": asked})
    assert out.status == "ok" and out.data["url"] == expected
    assert opened == [expected]


@pytest.mark.parametrize("bad", [
    "javascript:alert(1)",
    "mailto:someone@example.com",
    "ftp://example.com/file",
    "file:///C:/Windows/System32/cmd.exe",
    "https://user:pass@example.com/",
    "exa mple.com",
    "https://",
    "example.com:99999/",
    "https://example.com:notaport/",
])
def test_open_website_rejects_non_web_links(manager, opened, bad):
    out = manager.execute("open_website", {"url": bad})
    assert out.status == "failed" and opened == []


def test_open_website_reports_browser_failure(manager, monkeypatch):
    def boom(_uri):
        raise OSError("no browser")

    monkeypatch.setattr(windows_mod, "_open_uri", boom)
    out = manager.execute("open_website", {"url": "example.com"})
    assert out.status == "failed" and "couldn't open the browser" in out.message


def test_normalise_web_url_adds_https():
    assert windows_mod.normalise_web_url("www.example.com/a") == "https://www.example.com/a"
    with pytest.raises(ValueError):
        windows_mod.normalise_web_url("")
    with pytest.raises(ValueError, match="http and https"):
        windows_mod.normalise_web_url("javascript:alert(1)")


# --- email drafts -----------------------------------------------------------
def test_draft_email_opens_editable_draft_and_never_sends(manager, opened):
    out = manager.execute(
        "draft_email",
        {"to": "ann@example.com", "subject": "Hello there", "body": "Line one\nLine two & more"},
    )
    assert out.status == "ok" and out.data == {"to": "ann@example.com", "subject": "Hello there"}
    assert "Nothing was sent" in out.message
    assert len(opened) == 1
    uri = opened[0]
    assert uri.startswith("mailto:ann@example.com?")
    assert "subject=Hello%20there" in uri and "body=Line%20one%0ALine%20two%20%26%20more" in uri


@pytest.mark.parametrize("args", [
    {"to": "not-an-email", "subject": "", "body": "hi"},
    {"to": "ann@example", "subject": "", "body": "hi"},
    {"to": "ann@example.com", "subject": "bad\nsubject", "body": "hi"},
    {"to": "ann@example.com", "subject": "", "body": ""},
])
def test_draft_email_rejects_bad_input(manager, opened, args):
    out = manager.execute("draft_email", args)
    assert out.status == "invalid" or (out.status == "failed" and opened == [])
    assert opened == []


def test_draft_email_reports_app_failure(manager, monkeypatch):
    def boom(_uri):
        raise OSError("no mail app")

    monkeypatch.setattr(windows_mod, "_open_uri", boom)
    out = manager.execute("draft_email", {"to": "ann@example.com", "subject": "", "body": "hi"})
    assert out.status == "failed" and "couldn't open your email app" in out.message


# --- mute control -----------------------------------------------------------
def test_mute_tool_requires_a_running_voice_service(manager):
    out = manager.execute("set_voice_muted", {"muted": True})
    assert out.status == "failed" and "Voice is not running" in out.message


def test_mute_tool_mutes_and_unmutes(manager):
    voice = FakeVoice()
    manager.attach_voice(voice)
    muted = manager.execute("set_voice_muted", {"muted": True})
    assert muted.status == "ok" and muted.data == {"muted": True}
    assert "muted" in muted.message and voice.muted is True
    back = manager.execute("set_voice_muted", {"muted": False})
    assert back.status == "ok" and back.data == {"muted": False} and voice.muted is False
    assert voice.calls == [True, False]
