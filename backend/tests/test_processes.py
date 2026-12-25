from types import SimpleNamespace

import pytest

from app.tools import processes as processes_mod


class FakeProcess:
    def __init__(self, pid, name):
        self.pid = pid
        self.info = {"pid": pid, "name": name}
        self.terminated = False
        self.killed = False

    def terminate(self):
        self.terminated = True

    def kill(self):
        self.killed = True


def test_protected_and_own_process_names_are_refused():
    for bad in ("explorer", "explorer.exe", "EXPLORER.EXE", "svchost", "lsass.exe", "csrss", "System", "dwm.exe"):
        with pytest.raises(processes_mod.SecurityError):
            processes_mod._check_close_name(bad)


def test_paths_are_not_accepted_as_application_names():
    for bad in ("C:\\Windows\\notepad.exe", "sub/notepad", "note:pad"):
        with pytest.raises(processes_mod.SecurityError):
            processes_mod._check_close_name(bad)


def test_close_application_refuses_own_process(manager):
    own = processes_mod._own_name()
    if not own:
        pytest.skip("could not read the current process name")
    out = manager.execute("close_application", {"name": own})
    assert out.status == "denied" and out.confirmation_token is None
    assert "ZIMBA itself" in out.message


def test_protected_names_are_denied_before_any_confirmation(manager):
    out = manager.execute("close_application", {"name": "explorer.exe"})
    assert out.status == "denied" and out.confirmation_token is None
    assert "protected Windows process" in out.message


def test_list_running_apps_filters_protected_and_own(manager, monkeypatch):
    fakes = [
        FakeProcess(1, "explorer.exe"),
        FakeProcess(2, "chrome.exe"),
        FakeProcess(3, "Notepad.exe"),
        FakeProcess(4, "svchost.exe"),
        FakeProcess(5, processes_mod._own_name()),
        FakeProcess(2, "CHROME.EXE"),  # duplicate name collapses
    ]
    monkeypatch.setattr(processes_mod, "_running_processes", lambda: fakes)
    out = manager.execute("list_running_apps", {})
    assert out.status == "ok" and out.level == 0
    names = out.data["applications"]
    assert "chrome.exe" in names and "Notepad.exe" in names
    assert not any(n.lower() in processes_mod.PROTECTED_NAMES for n in names)
    assert processes_mod._own_name() not in names
    assert sorted(n.lower() for n in names) == ["chrome.exe", "chrome.exe", "notepad.exe"]


def test_close_application_asks_then_terminates_matches(manager, monkeypatch):
    fakes = [
        FakeProcess(101, "notepad.exe"),
        FakeProcess(102, "chrome.exe"),
        FakeProcess(103, "explorer.exe"),
    ]
    monkeypatch.setattr(processes_mod, "_running_processes", lambda: fakes)
    monkeypatch.setattr(processes_mod, "_terminate", lambda procs: [p.pid for p in procs])
    out = manager.execute("close_application", {"name": "notepad"})
    assert out.status == "confirmation_required" and out.level == 2 and out.voice_confirm is True
    assert out.message == "Sir, can I close the running application notepad?"
    done = manager.confirm(out.confirmation_token, True)
    assert done.status == "ok" and done.data["closed_pids"] == [101]
    assert fakes[1].terminated is False and fakes[2].terminated is False


def test_close_application_resolves_registered_exe_name(manager, safe, monkeypatch):
    # conftest registers "notepad" pointing at the Python executable, which is not running here.
    fakes = [FakeProcess(201, "python.exe"), FakeProcess(202, "other.exe")]
    monkeypatch.setattr(processes_mod, "_running_processes", lambda: fakes)
    monkeypatch.setattr(processes_mod, "_terminate", lambda procs: [p.pid for p in procs])
    if processes_mod._own_name() == "python.exe":
        pytest.skip("test process is python.exe, which is intentionally protected as ZIMBA itself")
    out = manager.execute("close_application", {"name": "notepad"})
    done = manager.confirm(out.confirmation_token, True)
    assert done.status == "ok" and done.data["closed_pids"] == [201]


def test_close_application_reports_when_nothing_matches(manager, monkeypatch):
    monkeypatch.setattr(processes_mod, "_running_processes", lambda: [FakeProcess(1, "something-else.exe")])
    out = manager.execute("close_application", {"name": "notepad"})
    done = manager.confirm(out.confirmation_token, True)
    assert done.status == "failed" and "No running application matches" in done.message


def test_running_process_failure_is_reported(manager, monkeypatch):
    def boom():
        raise RuntimeError("no process list")

    monkeypatch.setattr(processes_mod, "_running_processes", boom)
    assert manager.execute("list_running_apps", {}).status == "failed"
