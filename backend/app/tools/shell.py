"""Level 3 shell execution. Always asks for the page Confirm button, never a voice reply.

The command string is passed as a single argv item with shell=False. The model never
chooses the executable; only powershell.exe or cmd.exe from this module are used.
"""
from __future__ import annotations

import os
import subprocess
from typing import Dict, List, Literal

import psutil
from pydantic import Field

from app.security.permissions import PermissionLevel, SecurityError
from app.tools.base import StrictModel, Tool, ToolContext, ToolResult

MAX_OUTPUT_CHARS = 6000


class RunShellArgs(StrictModel):
    shell: Literal["powershell", "cmd"]
    command: str = Field(min_length=1, max_length=2000)
    timeout: int = Field(default=30, ge=1, le=120)


def _precheck_shell(args: RunShellArgs, _ctx: ToolContext) -> None:
    if "\x00" in args.command:
        raise SecurityError("The command contains an invalid character.")


def _describe_shell(args: RunShellArgs, _ctx: ToolContext) -> str:
    label = "PowerShell" if args.shell == "powershell" else "Command Prompt"
    return f"run this {label} command: {args.command}"


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        parent = psutil.Process(proc.pid)
        children = parent.children(recursive=True)
    except Exception:
        children = []
        parent = None
    for child in children:
        try:
            child.kill()
        except Exception:
            pass
    try:
        proc.kill()
    except Exception:
        pass
    if parent is not None:
        try:
            parent.kill()
        except Exception:
            pass


def run_shell(args: RunShellArgs, ctx: ToolContext) -> ToolResult:
    if os.name != "nt":
        return ToolResult(False, "PowerShell and Command Prompt are only available on Windows.")
    timeout = min(args.timeout, ctx.settings.shell_timeout_seconds)
    if args.shell == "powershell":
        argv = [
            "powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-Command", args.command,
        ]
    else:
        argv = ["cmd.exe", "/d", "/c", args.command]
    cwd = None
    for root in ctx.paths.roots:
        if root.is_dir():
            cwd = str(root)
            break
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            cwd=cwd,
            shell=False,
            creationflags=flags,
        )
    except OSError as exc:
        return ToolResult(False, f"I couldn't start {args.shell} ({exc.__class__.__name__}).")
    try:
        output, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        try:
            output, _ = proc.communicate(timeout=2)
        except Exception:
            output = b""
        text = (output or b"").decode("utf-8", errors="replace").strip()
        if len(text) > MAX_OUTPUT_CHARS:
            text = text[:MAX_OUTPUT_CHARS] + "\n[output truncated]"
        message = f"The command was stopped after {timeout} seconds."
        if text:
            message += f"\nOutput:\n{text}"
        return ToolResult(False, message, {"shell": args.shell, "exit_code": None, "timed_out": True, "output": text})
    text = (output or b"").decode("utf-8", errors="replace").replace("\r\n", "\n").strip()
    truncated = len(text) > MAX_OUTPUT_CHARS
    if truncated:
        text = text[:MAX_OUTPUT_CHARS] + "\n[output truncated]"
    data = {"shell": args.shell, "exit_code": proc.returncode, "timed_out": False, "output": text, "truncated": truncated}
    if proc.returncode != 0:
        message = f"The command finished with exit code {proc.returncode}."
        if text:
            message += f"\nOutput:\n{text}"
        return ToolResult(False, message, data)
    message = "The command completed successfully."
    if text:
        message += f"\nOutput:\n{text}"
    return ToolResult(True, message, data)


def build_shell_tools() -> Dict[str, Tool]:
    tools = [
        Tool(
            "run_shell",
            "Run a PowerShell or Command Prompt command after the user clicks Confirm (level 3).",
            PermissionLevel.HIGH, RunShellArgs, run_shell, _precheck_shell, _describe_shell,
        )
    ]
    return {t.name: t for t in tools}
