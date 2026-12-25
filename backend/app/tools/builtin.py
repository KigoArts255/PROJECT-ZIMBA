"""Built-in tools. Every computer action ZIMBA can take is defined here."""
from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path
from typing import Dict, Optional

import psutil
from pydantic import Field

from app.security.audit import SECRET_VALUE
from app.security.permissions import PermissionLevel
from app.tools.base import NoArgs, StrictModel, Tool, ToolContext, ToolResult

READABLE_SUFFIXES = {
    ".txt", ".md", ".py", ".json", ".csv", ".log", ".js", ".ts", ".tsx", ".html", ".css",
    ".yml", ".yaml", ".ini", ".toml", ".xml", ".sql", ".cfg",
}
BLOCKED_CREATE_SUFFIXES = {
    ".exe", ".dll", ".bat", ".cmd", ".ps1", ".vbs", ".msi", ".scr", ".com", ".lnk", ".jar", ".sh", ".reg",
    # Windows script and shortcut types that run or redirect when opened
    ".js", ".jse", ".vbe", ".wsf", ".wsh", ".hta", ".url", ".scf", ".pif", ".msc", ".cpl",
    ".ps1xml", ".psm1", ".psd1", ".appref-ms", ".gadget", ".application", ".msp", ".inf",
}  # .js stays readable (READABLE_SUFFIXES) but cannot be created
MAX_READ_BYTES = 5 * 1024 * 1024
MAX_SEARCH_VISITED = 20000
SECRET_HINT = re.compile(r"\b(password|passcode|pin|api[ _-]?key|secret|token)\b\s*(is|:|=)", re.I)


# --- argument models --------------------------------------------------------
class OpenApplicationArgs(StrictModel):
    name: str = Field(min_length=1, max_length=64)


class SearchFilesArgs(StrictModel):
    query: str = Field(min_length=1, max_length=100)
    directory: Optional[str] = Field(default=None, max_length=500)
    max_results: int = Field(default=20, ge=1, le=50)


class ReadFileArgs(StrictModel):
    path: str = Field(min_length=1, max_length=500)
    max_chars: int = Field(default=8000, ge=1, le=20000)


class PathArgs(StrictModel):
    path: str = Field(min_length=1, max_length=500)


class CreateFileArgs(StrictModel):
    path: str = Field(min_length=1, max_length=500)
    content: str = Field(default="", max_length=100_000)


class SetReminderArgs(StrictModel):
    message: str = Field(min_length=1, max_length=200)
    minutes: int = Field(ge=1, le=525_600)


class RememberArgs(StrictModel):
    text: str = Field(min_length=1, max_length=500)


class MemoryIdArgs(StrictModel):
    id: int = Field(ge=1)


# --- handlers ---------------------------------------------------------------
def get_time(_args: NoArgs, ctx: ToolContext) -> ToolResult:
    now = dt.datetime.fromtimestamp(ctx.clock()).astimezone()
    return ToolResult(True, now.strftime("It is %H:%M on %A, %d %B %Y."), {"iso": now.isoformat()})


def get_system_information(_args: NoArgs, _ctx: ToolContext) -> ToolResult:
    data: Dict[str, object] = {"cpu_percent": psutil.cpu_percent(interval=0.2)}
    data["memory_percent"] = psutil.virtual_memory().percent
    try:
        data["disk_percent"] = psutil.disk_usage(Path.home().anchor or "/").percent
    except OSError:
        data["disk_percent"] = None
    battery = None
    try:
        sensor = getattr(psutil, "sensors_battery", None)
        battery = sensor() if sensor else None
    except Exception:
        battery = None
    data["battery_percent"] = round(battery.percent) if battery else None
    data["charging"] = bool(battery.power_plugged) if battery else None
    try:
        stats = psutil.net_if_stats()
        data["network_up"] = any(
            s.isup and "loopback" not in name.lower() and name.lower() != "lo" for name, s in stats.items()
        )
    except Exception:
        data["network_up"] = None

    parts = [f"CPU {data['cpu_percent']:.0f}%", f"memory {data['memory_percent']:.0f}%"]
    if data["disk_percent"] is not None:
        parts.append(f"disk {data['disk_percent']:.0f}% used")
    if data["battery_percent"] is not None:
        parts.append(f"battery {data['battery_percent']}%" + (" (charging)" if data["charging"] else ""))
    if data["network_up"] is not None:
        parts.append("a network interface is up" if data["network_up"] else "no active network interface")
    summary = ", ".join(parts)
    return ToolResult(True, summary[0].upper() + summary[1:] + ".", data)


def list_applications(_args: NoArgs, ctx: ToolContext) -> ToolResult:
    names = ctx.apps.names()
    if not names:
        return ToolResult(True, "No applications are registered yet. Add them to data/apps.json.", {"applications": []})
    shown = names[:150]
    more = f" (and {len(names) - len(shown)} more; say the name to open one)" if len(names) > len(shown) else ""
    return ToolResult(True, "I can open: " + ", ".join(shown) + more + ".", {"applications": names, "shown": len(shown)})


def open_application(args: OpenApplicationArgs, ctx: ToolContext) -> ToolResult:
    try:
        name = ctx.apps.launch(args.name)
    except KeyError:
        known = ", ".join(ctx.apps.names()[:20]) or "none registered"
        return ToolResult(False, f"I don't have an application called '{args.name}'. Some registered apps: {known}.")
    except OSError as exc:
        return ToolResult(False, f"I couldn't start that application ({exc.__class__.__name__}).")
    return ToolResult(True, f"Opening {name}.", {"application": name})


def search_files(args: SearchFilesArgs, ctx: ToolContext) -> ToolResult:
    base = ctx.paths.resolve(args.directory) if args.directory else ctx.paths.roots[0]
    if not base.is_dir():
        return ToolResult(False, "That directory does not exist.")
    needle = args.query.lower()
    matches, visited, truncated = [], 0, False
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not (Path(dirpath) / d).is_symlink())
        for name in sorted(filenames) + dirnames:
            visited += 1
            if visited > MAX_SEARCH_VISITED:
                truncated = True
                break
            if needle in name.lower():
                matches.append(str(Path(dirpath) / name))
                if len(matches) >= args.max_results:
                    truncated = True
                    break
        if truncated:
            break
    if not matches:
        return ToolResult(True, f"No files or folders matching '{args.query}'.", {"matches": []})
    note = " (list is truncated)" if truncated else ""
    text = f"Found {len(matches)} match(es){note}:\n" + "\n".join(matches)
    return ToolResult(True, text, {"matches": matches, "truncated": truncated})


def read_file(args: ReadFileArgs, ctx: ToolContext) -> ToolResult:
    path = ctx.paths.resolve(args.path)
    if not path.is_file():
        return ToolResult(False, "That file does not exist.")
    if path.suffix.lower() not in READABLE_SUFFIXES:
        return ToolResult(False, f"I only read text-like files ({path.suffix or 'no extension'} is not supported).")
    if path.stat().st_size > MAX_READ_BYTES:
        return ToolResult(False, "That file is larger than 5 MB.")
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        text = handle.read(args.max_chars + 1)
    truncated = len(text) > args.max_chars
    text = text[: args.max_chars]
    suffix = " [truncated]" if truncated else ""
    return ToolResult(True, f"{path.name}:\n{text}{suffix}", {"path": str(path), "truncated": truncated})


def _name_problem(path: Path, roots) -> Optional[str]:
    """Reject names that Windows would silently rewrite or that hide data.

    Windows strips trailing dots and spaces ("evil.exe." becomes "evil.exe") and treats
    "name:stream" as an alternate data stream, so the extension check must not trust the raw name.
    """
    for root in roots:
        if path == root or root in path.parents:
            parts = path.relative_to(root).parts
            break
    else:
        parts = path.parts[1:]
    for part in parts:
        if ":" in part:
            return "Names containing ':' are not allowed."
        if part != part.rstrip(" ."):
            return "Names may not end with a dot or a space."
    return None


def create_folder(args: PathArgs, ctx: ToolContext) -> ToolResult:
    path = ctx.paths.resolve(args.path)
    problem = _name_problem(path, ctx.paths.roots)
    if problem:
        return ToolResult(False, problem)
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return ToolResult(False, f"I couldn't create that folder ({exc.__class__.__name__}).")
    return ToolResult(True, f"Folder ready: {path}", {"path": str(path)})


def create_file(args: CreateFileArgs, ctx: ToolContext) -> ToolResult:
    path = ctx.paths.resolve(args.path)
    problem = _name_problem(path, ctx.paths.roots)
    if problem:
        return ToolResult(False, problem)
    if path.suffix.lower() in BLOCKED_CREATE_SUFFIXES:
        return ToolResult(False, f"For safety I won't create {path.suffix} files.")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "x", encoding="utf-8", newline="") as handle:  # "x": never overwrite
            handle.write(args.content)
    except FileExistsError:
        return ToolResult(False, "A file with that name already exists, so I left it untouched.")
    except OSError as exc:
        return ToolResult(False, f"I couldn't create that file ({exc.__class__.__name__}).")
    return ToolResult(True, f"Created {path}", {"path": str(path)})


def _precheck_path(args: PathArgs, ctx: ToolContext) -> None:
    ctx.paths.resolve(args.path)


def _precheck_create_folder(args: PathArgs, ctx: ToolContext) -> None:
    from app.security.permissions import SecurityError

    path = ctx.paths.resolve(args.path)
    problem = _name_problem(path, ctx.paths.roots)
    if problem:
        raise SecurityError(problem)


def _precheck_create_file(args: CreateFileArgs, ctx: ToolContext) -> None:
    from app.security.permissions import SecurityError

    path = ctx.paths.resolve(args.path)
    problem = _name_problem(path, ctx.paths.roots)
    if problem:
        raise SecurityError(problem)
    if path.suffix.lower() in BLOCKED_CREATE_SUFFIXES:
        raise SecurityError(f"For safety I won't create {path.suffix} files.")


def _describe_folder(args: PathArgs, ctx: ToolContext) -> str:
    return f"create the folder {ctx.paths.resolve(args.path)}"


def _describe_create_file(args: CreateFileArgs, ctx: ToolContext) -> str:
    return f"create the file {ctx.paths.resolve(args.path)}"


def _describe_delete(args: PathArgs, ctx: ToolContext) -> str:
    return f"Permanently delete the file {ctx.paths.resolve(args.path)}"


def delete_file(args: PathArgs, ctx: ToolContext) -> ToolResult:
    path = ctx.paths.resolve(args.path)
    if ctx.paths.is_root(path):
        return ToolResult(False, "I won't delete a top-level safe folder.")
    if path.is_dir():
        return ToolResult(False, "I only delete single files, not folders.")
    if not path.exists():
        return ToolResult(False, "That file does not exist.")
    try:
        path.unlink()
    except OSError as exc:
        return ToolResult(False, f"I couldn't delete that file ({exc.__class__.__name__}).")
    return ToolResult(True, f"Deleted {path}", {"path": str(path)})


def set_reminder(args: SetReminderArgs, ctx: ToolContext) -> ToolResult:
    due = ctx.clock() + args.minutes * 60
    reminder_id = ctx.store.add_reminder(args.message, due)
    when = dt.datetime.fromtimestamp(due).astimezone().strftime("%H:%M on %d %B")
    return ToolResult(True, f"Reminder set for {when}: {args.message}", {"id": reminder_id, "due_at": due})


def remember(args: RememberArgs, ctx: ToolContext) -> ToolResult:
    if SECRET_VALUE.search(args.text) or SECRET_HINT.search(args.text):
        return ToolResult(False, "I won't store passwords, keys, or tokens in memory.")
    memory_id = ctx.store.add_memory(args.text)
    return ToolResult(True, f"I'll remember that (memory #{memory_id}).", {"id": memory_id})


def list_memories(_args: NoArgs, ctx: ToolContext) -> ToolResult:
    items = ctx.store.list_memories(limit=50)
    if not items:
        return ToolResult(True, "I haven't saved any memories yet.", {"memories": []})
    lines = [f"#{m['id']}: {m['text']}" for m in items]
    return ToolResult(True, "Saved memories:\n" + "\n".join(lines), {"memories": items})


def forget_memory(args: MemoryIdArgs, ctx: ToolContext) -> ToolResult:
    if ctx.store.delete_memory(args.id):
        return ToolResult(True, f"Forgot memory #{args.id}.")
    return ToolResult(False, f"There is no memory #{args.id}.")


def build_tools() -> Dict[str, Tool]:
    L = PermissionLevel
    tools = [
        Tool("get_time", "Current local date and time.", L.READ_ONLY, NoArgs, get_time),
        Tool("get_system_information", "CPU, memory, disk, battery and network status.", L.READ_ONLY, NoArgs, get_system_information),
        Tool("list_applications", "List the applications ZIMBA may open.", L.READ_ONLY, NoArgs, list_applications),
        Tool("open_application", "Open a registered application by name.", L.LOW, OpenApplicationArgs, open_application),
        Tool("search_files", "Search file and folder names inside the safe folders.", L.READ_ONLY, SearchFilesArgs, search_files),
        Tool("read_file", "Read a text file inside the safe folders.", L.READ_ONLY, ReadFileArgs, read_file),
        Tool("create_folder", "Create a folder inside the safe folders (asks first).", L.MEDIUM, PathArgs, create_folder, _precheck_create_folder, _describe_folder),
        Tool("create_file", "Create a new text file, never overwriting (asks first).", L.MEDIUM, CreateFileArgs, create_file, _precheck_create_file, _describe_create_file),
        Tool("delete_file", "Delete one file inside the safe folders (needs confirmation).", L.HIGH, PathArgs, delete_file, _precheck_path, _describe_delete),
        Tool("set_reminder", "Remind the user after a number of minutes.", L.LOW, SetReminderArgs, set_reminder),
        Tool("remember", "Save a fact the user explicitly asked to be remembered.", L.LOW, RememberArgs, remember),
        Tool("list_memories", "List saved memories.", L.READ_ONLY, NoArgs, list_memories),
        Tool("forget_memory", "Delete a saved memory by id.", L.LOW, MemoryIdArgs, forget_memory),
    ]
    return {t.name: t for t in tools}
