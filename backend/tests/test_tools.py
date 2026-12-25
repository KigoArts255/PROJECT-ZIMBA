import os

import pytest


def run(manager, tool_name, **args):
    return manager.execute(tool_name, args)


def run_ok(manager, tool_name, **args):
    """Run a tool, approving the level-2 confirmation it asks for."""
    out = run(manager, tool_name, **args)
    if out.status == "confirmation_required":
        assert out.voice_confirm is True
        out = manager.confirm(out.confirmation_token, True)
    return out


def test_time_and_system(manager):
    assert run(manager, "get_time").status == "ok"
    out = run(manager, "get_system_information")
    assert out.status == "ok" and 0 <= out.data["cpu_percent"] <= 100
    assert 0 <= out.data["memory_percent"] <= 100


def test_open_application_only_via_registry(manager, launched):
    assert run(manager, "open_application", name="Notepad").status == "ok"
    assert len(launched) == 1
    for bad in ("ghost", "C:\\Windows\\System32\\cmd.exe", "/bin/sh", "notepad; rm -rf /"):
        assert run(manager, "open_application", name=bad).status == "failed"
    assert len(launched) == 1  # nothing else started


def test_open_application_oserror_is_reported(app, manager):
    def boom(_path):
        raise PermissionError("nope")

    manager.ctx.apps._launcher = boom
    out = run(manager, "open_application", name="notepad")
    assert out.status == "failed" and "couldn" in out.message


def test_list_applications_hides_missing(manager):
    names = run(manager, "list_applications").data["applications"]
    assert "notepad" in names and "ghost" not in names


def test_app_registry_scans_trusted_shortcuts_and_skips_noise(tmp_path, monkeypatch):
    from app.tools import apps as apps_mod

    start = tmp_path / "Start Menu"
    start.mkdir()
    (start / "My Notes.lnk").write_text("shortcut")
    (start / "Paint Pro (64-bit).lnk").write_text("shortcut")
    (start / "Uninstall Helper.lnk").write_text("x")
    (start / "Startup").mkdir()
    (start / "Startup" / "Boot Thing.lnk").write_text("x")
    monkeypatch.setattr(apps_mod, "_registry_apps", lambda: {"registry app": r"C:\Program Files\App\app.exe"})
    registry = apps_mod.AppRegistry(tmp_path / "data", launcher=lambda p: None, scan=True, scan_dirs=[start])
    names = registry.names()
    assert "my notes" in names and "registry app" in names
    assert "uninstall helper" not in names and "boot thing" not in names
    assert registry.resolve_name("My Notes") == "my notes"
    assert registry.resolve_name("paint pro") == "paint pro (64-bit)"  # unique prefix match
    assert str(start / "My Notes.lnk") == registry._apps["my notes"]


def test_scan_off_leaves_config_apps_only(app, settings):
    from app.tools.apps import AppRegistry

    reg = AppRegistry(settings.data_dir, launcher=lambda p: None, scan=False)
    assert reg.resolve_name("notepad") == "notepad"  # from apps.json in the test fixture
    assert reg.resolve_name("my notes") is None


def test_create_read_search_delete_flow(manager, safe):
    assert run_ok(manager, "create_folder", path="docs").status == "ok"
    assert run_ok(manager, "create_file", path="docs/report.txt", content="hello world").status == "ok"
    again = run_ok(manager, "create_file", path="docs/report.txt", content="overwrite")
    assert again.status == "failed"
    assert (safe / "docs" / "report.txt").read_text() == "hello world"
    read = run(manager, "read_file", path="docs/report.txt")
    assert read.status == "ok" and "hello world" in read.message
    found = run(manager, "search_files", query="REPORT")
    assert found.status == "ok" and len(found.data["matches"]) == 1
    assert run(manager, "search_files", query="zzz").data["matches"] == []


def test_read_file_limits(manager, safe):
    (safe / "big.txt").write_text("x" * 100)
    out = run(manager, "read_file", path="big.txt", max_chars=10)
    assert out.data["truncated"] is True and out.message.split("\n", 1)[1].count("x") == 10
    (safe / "bin.exe").write_bytes(b"MZ")
    assert run(manager, "read_file", path="bin.exe").status == "failed"
    assert run(manager, "read_file", path="missing.txt").status == "failed"


def test_blocked_extensions_and_outside_paths(manager, safe, tmp_path):
    blocked = run(manager, "create_file", path="x.ps1", content="Remove-Item")
    assert blocked.status in ("failed", "denied") and blocked.confirmation_token is None
    assert not (safe / "x.ps1").exists()
    for tool in ("create_file", "create_folder", "read_file", "delete_file"):
        out = run(manager, tool, path="../escape")
        assert out.status == "denied", tool
    assert not (tmp_path / "escape").exists()


def test_script_and_shortcut_types_cannot_be_created_but_js_is_readable(manager, safe):
    for ext in (".js", ".hta", ".wsf", ".vbe", ".jse", ".url", ".scf", ".pif", ".HTA"):
        out = run(manager, "create_file", path=f"x{ext}", content="x")
        assert out.status in ("failed", "denied") and out.confirmation_token is None, ext
    assert list(safe.iterdir()) == []
    (safe / "app.js").write_text("console.log(1)")
    assert run(manager, "read_file", path="app.js").status == "ok"


def test_windows_name_tricks_are_rejected(manager, safe):
    for bad in ("evil.exe.", "evil.exe ", "evil.ps1.", "a.txt:evil.exe", "sub./x.txt", "dir:stream/x.txt"):
        out = run(manager, "create_file", path=bad, content="x")
        assert out.status in ("failed", "denied") and out.confirmation_token is None, bad
    assert run(manager, "create_folder", path="bad.").status in ("failed", "denied")
    assert run(manager, "create_folder", path="bad:name").status in ("failed", "denied")
    assert list(safe.iterdir()) == []
    assert run_ok(manager, "create_file", path="notes/ok.txt", content="fine").status == "ok"


def test_search_does_not_leave_safe_dir(manager, safe):
    assert run(manager, "search_files", query="a", directory="/").status == "denied"


@pytest.mark.skipif(os.name == "nt", reason="symlinks need privileges on Windows")
def test_search_skips_symlinked_dirs(manager, safe, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "needle.txt").write_text("x")
    (safe / "link").symlink_to(outside)
    assert run(manager, "search_files", query="needle").data["matches"] == []


def test_delete_requires_confirmation_and_is_single_use(manager, safe):
    target = safe / "old.txt"
    target.write_text("bye")
    pending = run(manager, "delete_file", path="old.txt")
    assert pending.status == "confirmation_required" and target.exists()
    cancelled = manager.confirm(pending.confirmation_token, False)
    assert cancelled.status == "cancelled" and target.exists()
    pending = run(manager, "delete_file", path="old.txt")
    done = manager.confirm(pending.confirmation_token, True)
    assert done.status == "ok" and not target.exists()
    from app.security.permissions import SecurityError

    with pytest.raises(SecurityError):
        manager.confirm(pending.confirmation_token, True)


def test_delete_refuses_folders_and_roots(manager, safe):
    (safe / "d").mkdir()
    for path in ("d", "."):
        token = run(manager, "delete_file", path=path).confirmation_token
        assert manager.confirm(token, True).status == "failed"
    assert (safe / "d").is_dir() and safe.is_dir()


def test_reminders_memory(manager):
    assert run(manager, "set_reminder", message="stretch", minutes=5).status == "ok"
    assert run(manager, "set_reminder", message="x", minutes=0).status == "invalid"
    assert run(manager, "set_reminder", message="x", minutes=10**9).status == "invalid"
    mem = run(manager, "remember", text="my sister is called Amani")
    assert mem.status == "ok"
    assert "Amani" in run(manager, "list_memories").message
    assert run(manager, "remember", text="my password is hunter2").status == "failed"
    assert run(manager, "remember", text="key sk-abcdefghijklmnopqrstuvwx").status == "failed"
    assert run(manager, "forget_memory", id=mem.data["id"]).status == "ok"
    assert run(manager, "forget_memory", id=mem.data["id"]).status == "failed"


def test_invalid_unknown_and_extra_args(manager):
    assert manager.execute("rm_rf", {}).status == "unknown_tool"
    assert manager.execute(None, {}).status == "unknown_tool"
    assert manager.execute("get_time", {"x": 1}).status == "invalid"
    assert manager.execute("open_application", {}).status == "invalid"
    assert manager.execute("open_application", {"name": 5}).status == "invalid"
    assert manager.execute("open_application", "notepad").status == "invalid"
    assert manager.execute("get_time", None).status == "ok"


def test_permission_ceiling(app, manager):
    import dataclasses

    manager.settings = dataclasses.replace(manager.settings, max_permission_level=1)
    assert run(manager, "create_file", path="a.txt").status == "denied"
    assert run(manager, "delete_file", path="a.txt").status == "denied"
    assert run(manager, "get_time").status == "ok"


def test_handler_crash_is_contained(manager):
    from app.tools import manager as mod
    from app.tools.base import NoArgs, Tool
    from app.security.permissions import PermissionLevel

    def explode(_a, _c):
        raise RuntimeError("secret internals")

    manager.tools["boom"] = Tool("boom", "x", PermissionLevel.READ_ONLY, NoArgs, explode)
    out = manager.execute("boom", {})
    assert out.status == "failed" and "secret internals" not in out.message


def test_audit_trail_records_without_secrets(manager, app):
    manager.execute("remember", {"text": "token sk-abcdefghijklmnopqrstuvwx"})
    rows = app.state.store.list_audit()
    assert rows and all("sk-abcdefghijklmnop" not in r["payload"] for r in rows)
