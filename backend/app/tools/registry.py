"""All tools ZIMBA exposes, in one place."""
from __future__ import annotations

from typing import Dict

from app.tools import builtin, calendar, control, email, files, processes, shell, web, windows
from app.tools.base import Tool


def build_tools() -> Dict[str, Tool]:
    tools: Dict[str, Tool] = {}
    for group in (
        builtin.build_tools(),
        web.build_web_tools(),
        shell.build_shell_tools(),
        windows.build_windows_tools(),
        files.build_file_tools(),
        processes.build_process_tools(),
        calendar.build_calendar_tools(),
        email.build_email_tools(),
        control.build_control_tools(),
    ):
        tools.update(group)
    return tools
