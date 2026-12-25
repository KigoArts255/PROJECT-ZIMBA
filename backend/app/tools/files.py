"""File and folder management tools inside the safe folders.

Move, copy, rename and organize ask first (level 2). Destructive names (executable/script
extensions) and symbolic links are refused, and existing files are never overwritten.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import Field

from app.security.permissions import PermissionLevel, SecurityError
from app.tools.base import StrictModel, Tool, ToolContext, ToolResult
from app.tools.builtin import BLOCKED_CREATE_SUFFIXES, _name_problem

CATEGORIES: Dict[str, set] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".tif", ".tiff", ".heic", ".ico"},
    "Documents": {".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".ppt", ".pptx", ".xls", ".xlsx", ".csv", ".odp", ".ods", ".epub"},
    "Audio": {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".wma", ".opus"},
    "Video": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv", ".m4v"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso"},
    "Code": {".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".json", ".xml", ".yml", ".yaml", ".sql", ".java", ".c", ".cpp", ".h", ".cs", ".php", ".rb", ".go", ".rs", ".sh", ".ipynb"},
    "Programs": {".exe", ".msi", ".bat", ".cmd", ".lnk", ".ps1", ".appref-ms"},
}
MAX_ORGANIZE_FILES = 500


class ListDirectoryArgs(StrictModel):
    path: Optional[str] = Field(default=None, max_length=500)
    max_entries: int = Field(default=100, ge=1, le=500)


class MovePathArgs(StrictModel):
    source: str = Field(min_length=1, max_length=500)
    destination: str = Field(min_length=1, max_length=500)


class CopyPathArgs(StrictModel):
    source: str = Field(min_length=1, max_length=500)
    destination: str = Field(min_length=1, max_length=500)


class RenamePathArgs(StrictModel):
    path: str = Field(min_length=1, max_length=500)
    new_name: str = Field(min_length=1, max_length=200)


class OrganizeFolderArgs(StrictModel):
    path: Optional[str] = Field(default=None, max_length=500)


def _precheck_pair(args, ctx: ToolContext) -> None:
    ctx.paths.resolve(args.source)
    ctx.paths.resolve(args.destination)


def _precheck_single(args, ctx: ToolContext) -> None:
    ctx.paths.resolve(args.path)


def _precheck_optional(args, ctx: ToolContext) -> None:
    if args.path:
        ctx.paths.resolve(args.path)


def _describe_move(args: MovePathArgs, ctx: ToolContext) -> str:
    return f"move {ctx.paths.resolve(args.source)} to {ctx.paths.resolve(args.destination)}"


def _describe_copy(args: CopyPathArgs, ctx: ToolContext) -> str:
    return f"copy {ctx.paths.resolve(args.source)} to {ctx.paths.resolve(args.destination)}"


def _describe_rename(args: RenamePathArgs, ctx: ToolContext) -> str:
    return f"rename {ctx.paths.resolve(args.path)} to {args.new_name}"


def _describe_organize(args: OrganizeFolderArgs, ctx: ToolContext) -> str:
    base = ctx.paths.resolve(args.path) if args.path else ctx.paths.roots[0]
    return f"organize the files in {base} into subfolders by type"


def _destination_problem(destination: Path, source: Optional[Path] = None) -> Optional[str]:
    if destination.suffix.lower() in BLOCKED_CREATE_SUFFIXES:
        return f"For safety I won't create {destination.suffix} files."
    if source is not None and destination == source:
        return "The destination is the same as the source."
    if source is not None and source in destination.parents:
        return "I won't move or copy a folder into itself."
    if destination.exists():
        return "Something with that name already exists, so I left it untouched."
    return None


def list_directory(args: ListDirectoryArgs, ctx: ToolContext) -> ToolResult:
    base = ctx.paths.resolve(args.path) if args.path else ctx.paths.roots[0]
    if not base.is_dir():
        return ToolResult(False, "That folder does not exist.")
    try:
        entries = sorted(base.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except OSError as exc:
        return ToolResult(False, f"I couldn't read that folder ({exc.__class__.__name__}).")
    shown = entries[: args.max_entries]
    rows: List[str] = []
    for entry in shown:
        try:
            if entry.is_dir():
                rows.append(entry.name + os.sep)
            else:
                rows.append(f"{entry.name} ({entry.stat().st_size} bytes)")
        except OSError:
            rows.append(entry.name)
    if not rows:
        return ToolResult(True, f"{base} is empty.", {"path": str(base), "entries": []})
    note = f" ({len(entries) - len(shown)} more not shown)" if len(entries) > len(shown) else ""
    return ToolResult(True, f"Contents of {base}{note}:\n" + "\n".join(rows), {"path": str(base), "entries": [e.name for e in shown], "truncated": len(entries) > len(shown)})


def _checked_pair(args, ctx: ToolContext):
    source = ctx.paths.resolve(args.source)
    destination = ctx.paths.resolve(args.destination)
    if ctx.paths.is_root(source) or ctx.paths.is_root(destination):
        raise SecurityError("I won't move or copy a top-level safe folder.")
    if not source.exists():
        raise SecurityError("The source does not exist.")
    if source.is_symlink() or destination.is_symlink():
        raise SecurityError("Symbolic links are not moved or copied.")
    problem = _name_problem(destination, ctx.paths.roots)
    if problem:
        raise SecurityError(problem)
    problem = _destination_problem(destination, source)
    if problem:
        raise SecurityError(problem)
    return source, destination


def move_path(args: MovePathArgs, ctx: ToolContext) -> ToolResult:
    try:
        source, destination = _checked_pair(args, ctx)
    except SecurityError as exc:
        return ToolResult(False, str(exc))
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(destination))
    except (OSError, shutil.Error) as exc:
        return ToolResult(False, f"I couldn't move that ({exc.__class__.__name__}).")
    return ToolResult(True, f"Moved {source} to {destination}", {"source": str(source), "destination": str(destination)})


def copy_path(args: CopyPathArgs, ctx: ToolContext) -> ToolResult:
    try:
        source, destination = _checked_pair(args, ctx)
    except SecurityError as exc:
        return ToolResult(False, str(exc))
    if source.is_dir():
        for item in source.rglob("*"):
            if item.is_symlink():
                return ToolResult(False, "That folder contains symbolic links, so I won't copy it.")
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(str(source), str(destination), symlinks=False)
        else:
            shutil.copy2(str(source), str(destination))
    except (OSError, shutil.Error) as exc:
        return ToolResult(False, f"I couldn't copy that ({exc.__class__.__name__}).")
    return ToolResult(True, f"Copied {source} to {destination}", {"source": str(source), "destination": str(destination)})


def rename_path(args: RenamePathArgs, ctx: ToolContext) -> ToolResult:
    source = ctx.paths.resolve(args.path)
    if ctx.paths.is_root(source):
        return ToolResult(False, "I won't rename a top-level safe folder.")
    if not source.exists():
        return ToolResult(False, "That file or folder does not exist.")
    if source.is_symlink():
        return ToolResult(False, "Symbolic links are not renamed.")
    new_name = args.new_name.strip()
    if (
        not new_name or new_name in (".", "..") or any(sep in new_name for sep in ("/", "\\"))
        or ":" in new_name or new_name != new_name.rstrip(" .")
    ):
        return ToolResult(False, "Use a plain file name without folders, ':' or a trailing dot or space.")
    destination = source.with_name(new_name)
    try:
        destination = ctx.paths.resolve(str(destination))
    except SecurityError as exc:
        return ToolResult(False, str(exc))
    problem = _destination_problem(destination, source)
    if problem:
        return ToolResult(False, problem)
    try:
        source.rename(destination)
    except OSError as exc:
        return ToolResult(False, f"I couldn't rename that ({exc.__class__.__name__}).")
    return ToolResult(True, f"Renamed {source.name} to {destination.name}", {"path": str(destination)})


def _category_for(suffix: str) -> str:
    suffix = suffix.lower()
    for category, extensions in CATEGORIES.items():
        if suffix in extensions:
            return category
    return "Other"


def organize_folder(args: OrganizeFolderArgs, ctx: ToolContext) -> ToolResult:
    base = ctx.paths.resolve(args.path) if args.path else ctx.paths.roots[0]
    if not base.is_dir():
        return ToolResult(False, "That folder does not exist.")
    try:
        files = [p for p in sorted(base.iterdir(), key=lambda p: p.name.lower()) if p.is_file() and not p.is_symlink()]
    except OSError as exc:
        return ToolResult(False, f"I couldn't read that folder ({exc.__class__.__name__}).")
    if len(files) > MAX_ORGANIZE_FILES:
        return ToolResult(False, f"That folder has more than {MAX_ORGANIZE_FILES} files; I won't rearrange it in one go.")
    moved = 0
    folders = set()
    for source in files:
        category = _category_for(source.suffix)
        target_dir = base / category
        target = target_dir / source.name
        if target_dir.exists() and not target_dir.is_dir():
            continue
        if target.exists():
            counter = 2
            while True:
                candidate = target_dir / f"{source.stem} ({counter}){source.suffix}"
                if not candidate.exists():
                    target = candidate
                    break
                counter += 1
        try:
            target_dir.mkdir(exist_ok=True)
            source.rename(target)
        except OSError:
            continue
        moved += 1
        folders.add(category)
    if moved == 0:
        return ToolResult(True, f"No loose files to organize in {base}.", {"organized": 0, "folders": []})
    return ToolResult(
        True,
        f"Organized {moved} file(s) in {base} into: {', '.join(sorted(folders))}.",
        {"organized": moved, "folders": sorted(folders)},
    )


def build_file_tools() -> Dict[str, Tool]:
    L = PermissionLevel
    tools = [
        Tool("list_directory", "List files and folders inside a safe folder.", L.READ_ONLY, ListDirectoryArgs, list_directory),
        Tool("move_path", "Move a file or folder to another place inside the safe folders (asks first).", L.MEDIUM, MovePathArgs, move_path, _precheck_pair, _describe_move),
        Tool("copy_path", "Copy a file or folder inside the safe folders (asks first).", L.MEDIUM, CopyPathArgs, copy_path, _precheck_pair, _describe_copy),
        Tool("rename_path", "Rename a file or folder inside the safe folders (asks first).", L.MEDIUM, RenamePathArgs, rename_path, _precheck_single, _describe_rename),
        Tool("organize_folder", "Group loose files into subfolders by type (asks first).", L.MEDIUM, OrganizeFolderArgs, organize_folder, _precheck_optional, _describe_organize),
    ]
    return {t.name: t for t in tools}
