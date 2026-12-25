"""Running-application tools. Closing an app asks first and never touches Windows system processes."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Set

import psutil
from pydantic import Field

from app.security.permissions import PermissionLevel, SecurityError
from app.tools.base import NoArgs, StrictModel, Tool, ToolContext, ToolResult

PROTECTED_NAMES: Set[str] = {
    "system", "idle", "registry", "memory compression", "secure system", "system interrupts",
    "smss.exe", "csrss.exe", "wininit.exe", "services.exe", "lsass.exe", "winlogon.exe",
    "svchost.exe", "dwm.exe", "explorer.exe", "fontdrvhost.exe", "sihost.exe", "taskhostw.exe",
    "searchhost.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe",
    "applicationframehost.exe", "ctfmon.exe", "audiodg.exe", "spoolsv.exe", "msmpeng.exe",
    "securityhealthservice.exe", "securityhealthsystray.exe", "runtimebroker.exe",
    "lockapp.exe", "systemsettings.exe", "searchapp.exe", "textinputhost.exe", "wmiprvse.exe",
}


class CloseApplicationArgs(StrictModel):
    name: str = Field(min_length=1, max_length=64)


def _safe_process_name(raw: str) -> str:
    text = " ".join(str(raw).lower().split())
    if not text or any(ch in text for ch in "\\/:"):
        raise SecurityError("Use the application name, not a file path.")
    if len(text) > 64:
        raise SecurityError("That application name is too long.")
    return text


def _own_name() -> str:
    try:
        current = psutil.Process(os.getpid())
        return (current.name() or "").lower()
    except Exception:
        return ""


def _check_close_name(name: str) -> str:
    key = _safe_process_name(name)
    base = key[:-4] if key.endswith(".exe") else key
    if base + ".exe" in PROTECTED_NAMES or base in PROTECTED_NAMES:
        raise SecurityError("That is a protected Windows process, so I won't close it.")
    own = _own_name()
    if own and (key == own or key + ".exe" == own):
        raise SecurityError("That would close ZIMBA itself, so I won't do it.")
    return key


def _precheck_close(args: CloseApplicationArgs, _ctx: ToolContext) -> None:
    _check_close_name(args.name)


def _describe_close(args: CloseApplicationArgs, _ctx: ToolContext) -> str:
    return f"close the running application {args.name}"


def _candidate_names(name: str, ctx: ToolContext) -> Set[str]:
    base = name[:-4] if name.endswith(".exe") else name
    candidates = {base, base + ".exe"}
    try:
        registered = ctx.apps.resolve_name(name)
    except Exception:
        registered = None
    if registered:
        path = ctx.apps._apps.get(registered, "")
        exe = Path(path).name.lower() if path.lower().endswith(".exe") else ""
        if exe:
            candidates.add(exe)
            candidates.add(exe[:-4])
    return candidates


def _running_processes():
    return list(psutil.process_iter(["pid", "name"]))


def _terminate(procs: List[psutil.Process]) -> List[int]:
    for proc in procs:
        try:
            proc.terminate()
        except psutil.Error:
            pass
    try:
        _gone, alive = psutil.wait_procs(procs, timeout=2)
    except Exception:
        alive = []
    for proc in alive:
        try:
            proc.kill()
        except psutil.Error:
            pass
    closed = []
    for proc in procs:
        try:
            closed.append(proc.pid)
        except Exception:
            pass
    return closed


def list_running_apps(_args: NoArgs, _ctx: ToolContext) -> ToolResult:
    names: Set[str] = set()
    own_pid = os.getpid()
    own_name = _own_name()
    try:
        processes = _running_processes()
    except Exception as exc:
        return ToolResult(False, f"I couldn't list running applications ({exc.__class__.__name__}).")
    for proc in processes:
        try:
            if proc.pid == own_pid:
                continue
            proc_name = (proc.info.get("name") or "").strip()
        except Exception:
            continue
        low = proc_name.lower()
        if not low or low in PROTECTED_NAMES or (own_name and low == own_name):
            continue
        names.add(proc_name)
    ordered = sorted(names, key=str.lower)
    if not ordered:
        return ToolResult(True, "No running applications found.", {"applications": []})
    shown = ordered[:100]
    more = f" (and {len(ordered) - len(shown)} more)" if len(ordered) > len(shown) else ""
    return ToolResult(True, "Running applications: " + ", ".join(shown) + more + ".", {"applications": ordered})


def close_application(args: CloseApplicationArgs, ctx: ToolContext) -> ToolResult:
    try:
        key = _check_close_name(args.name)
    except SecurityError as exc:
        return ToolResult(False, str(exc))
    candidates = _candidate_names(key, ctx)
    own_pid = os.getpid()
    own_name = _own_name()
    targets = []
    try:
        processes = _running_processes()
    except Exception as exc:
        return ToolResult(False, f"I couldn't list running applications ({exc.__class__.__name__}).")
    for proc in processes:
        try:
            pid = proc.pid
            proc_name = (proc.info.get("name") or "").strip().lower()
        except Exception:
            continue
        if pid == own_pid:
            continue
        if proc_name in PROTECTED_NAMES or (own_name and proc_name == own_name):
            continue
        if proc_name in candidates:
            targets.append(proc)
    if not targets:
        return ToolResult(False, f"No running application matches '{args.name}'.")
    closed = _terminate(targets)
    return ToolResult(
        True,
        f"Closed {len(closed)} process(es) for {args.name}.",
        {"application": args.name, "closed_pids": closed},
    )


def build_process_tools() -> Dict[str, Tool]:
    L = PermissionLevel
    tools = [
        Tool("list_running_apps", "List running user applications.", L.READ_ONLY, NoArgs, list_running_apps),
        Tool("close_application", "Close a running application by name (asks first).", L.MEDIUM, CloseApplicationArgs, close_application, _precheck_close, _describe_close),
    ]
    return {t.name: t for t in tools}
