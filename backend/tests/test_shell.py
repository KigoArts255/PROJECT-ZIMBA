import subprocess

from app.ai.orchestrator import Orchestrator
from app.tools import shell


class FakeProc:
    next_returncode = 0
    next_output = b"hello\r\n"
    next_timeout = False
    started = []
    pid = 999999

    def __init__(self, argv, **kwargs):
        FakeProc.started.append((argv, kwargs))
        self.returncode = FakeProc.next_returncode
        self._raised = False

    def communicate(self, timeout=None):
        if FakeProc.next_timeout and not self._raised:
            self._raised = True
            raise subprocess.TimeoutExpired(999999, timeout or 1)
        return FakeProc.next_output, None

    def kill(self):
        pass


def install_fake_popen(monkeypatch):
    FakeProc.started = []
    FakeProc.next_returncode = 0
    FakeProc.next_output = b"hello\r\n"
    FakeProc.next_timeout = False
    monkeypatch.setattr(shell.subprocess, "Popen", FakeProc)


def test_run_shell_is_level_3_and_never_confirmed_by_voice(manager):
    out = manager.execute("run_shell", {"shell": "powershell", "command": "Get-Date"})
    assert out.status == "confirmation_required"
    assert out.level == 3 and out.voice_confirm is False
    assert out.message == "Sir, can I run this PowerShell command: Get-Date?"


def test_run_shell_validates_arguments_before_asking(manager):
    assert manager.execute("run_shell", {"shell": "bash", "command": "ls"}).status == "invalid"
    bad = manager.execute("run_shell", {"shell": "cmd", "command": "echo a\x00b"})
    assert bad.status == "denied" and bad.confirmation_token is None
    assert manager.execute("run_shell", {"shell": "cmd", "command": ""}).status == "invalid"


def test_confirmed_cmd_uses_fixed_argv_and_shell_false(manager, monkeypatch):
    install_fake_popen(monkeypatch)
    out = manager.execute("run_shell", {"shell": "cmd", "command": "echo hello"})
    done = manager.confirm(out.confirmation_token, True)
    assert done.status == "ok" and "hello" in done.message
    assert done.data["exit_code"] == 0 and done.data["timed_out"] is False
    argv, kwargs = FakeProc.started[0]
    assert argv == ["cmd.exe", "/d", "/c", "echo hello"]
    assert kwargs["shell"] is False


def test_confirmed_powershell_uses_fixed_argv(manager, monkeypatch):
    install_fake_popen(monkeypatch)
    out = manager.execute("run_shell", {"shell": "powershell", "command": "Write-Output 'hi; there' | Out-String"})
    done = manager.confirm(out.confirmation_token, True)
    assert done.status == "ok"
    argv, kwargs = FakeProc.started[0]
    assert argv[:6] == [
        "powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command",
    ]
    # The command stays a single argv item, so cmd/PowerShell metacharacters do not become argv splitting.
    assert argv[6] == "Write-Output 'hi; there' | Out-String" and kwargs["shell"] is False


def test_failed_exit_code_is_reported(manager, monkeypatch):
    install_fake_popen(monkeypatch)
    FakeProc.next_returncode = 2
    FakeProc.next_output = b"something went wrong\r\n"
    out = manager.execute("run_shell", {"shell": "cmd", "command": "exit 2"})
    done = manager.confirm(out.confirmation_token, True)
    assert done.status == "failed" and done.data["exit_code"] == 2
    assert "something went wrong" in done.message


def test_timed_out_command_is_stopped(manager, monkeypatch):
    install_fake_popen(monkeypatch)
    FakeProc.next_timeout = True
    out = manager.execute("run_shell", {"shell": "cmd", "command": "ping -t 127.0.0.1", "timeout": 1})
    done = manager.confirm(out.confirmation_token, True)
    assert done.status == "failed" and done.data["timed_out"] is True
    assert "stopped after 1 seconds" in done.message


def test_shell_is_refused_off_windows(manager, monkeypatch):
    install_fake_popen(monkeypatch)
    monkeypatch.setattr(shell.os, "name", "posix")
    out = manager.execute("run_shell", {"shell": "cmd", "command": "echo hi"})
    done = manager.confirm(out.confirmation_token, True)
    assert done.status == "failed" and "only available on Windows" in done.message
    assert FakeProc.started == []


def test_voice_so_cannot_approve_level_3_and_token_stays_pending(app, monkeypatch):
    install_fake_popen(monkeypatch)
    orch = Orchestrator(app.state.settings, RuleScript(), app.state.manager, app.state.store)
    res = orch.handle("run powershell Get-Date")
    assert res.confirmation is not None
    assert res.confirmation["level"] == 3 and res.confirmation["voice_confirm"] is False
    assert "click confirm" in res.reply.lower()

    refused = orch.handle("so", res.conversation_id)
    assert "level 3" in refused.reply and "click confirm" in refused.reply.lower()
    assert refused.tool_events == [] and FakeProc.started == []
    assert app.state.manager.confirmations.peek(res.confirmation["token"]) is not None

    # The page button can still approve it afterwards.
    done = orch.confirm(res.confirmation["token"], True)
    assert done.status == "ok" and len(FakeProc.started) == 1


def test_voice_cancel_discards_a_level_3_action(app, monkeypatch):
    install_fake_popen(monkeypatch)
    orch = Orchestrator(app.state.settings, RuleScript(), app.state.manager, app.state.store)
    res = orch.handle("run powershell Get-Date")
    cancelled = orch.handle("cancel that", res.conversation_id)
    assert cancelled.tool_events[0]["status"] == "cancelled"
    assert FakeProc.started == []
    assert app.state.manager.confirmations.latest() is None


class RuleScript:
    """Tiny provider that turns one fixed prompt into a run_shell call."""

    name = "script"

    def generate_response(self, messages, tools=None):
        if messages[-1]["role"] == "tool":
            return '{"reply": "done", "tool_call": null}'
        return (
            '{"reply": "", "tool_call": {"name": "run_shell", '
            '"arguments": {"shell": "powershell", "command": "Get-Date"}}}'
        )
