"""Application registry. The model can only name an app; it can never supply a path."""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional

logger = logging.getLogger("zimba.apps")

ALIASES = {
    "google chrome": "chrome",
    "visual studio code": "vscode",
    "vs code": "vscode",
    "code": "vscode",
    "microsoft edge": "edge",
    "calc": "calculator",
    "file explorer": "explorer",
    "windows explorer": "explorer",
}


def _windows_defaults() -> Dict[str, List[str]]:
    local = os.environ.get("LOCALAPPDATA", "")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    j = os.path.join
    return {
        "notepad": ["notepad.exe"],
        "calculator": ["calc.exe"],
        "explorer": ["explorer.exe"],
        "chrome": [
            j(pf, "Google", "Chrome", "Application", "chrome.exe"),
            j(pf86, "Google", "Chrome", "Application", "chrome.exe"),
            j(local, "Google", "Chrome", "Application", "chrome.exe"),
        ],
        "edge": [j(pf86, "Microsoft", "Edge", "Application", "msedge.exe")],
        "vscode": [
            j(local, "Programs", "Microsoft VS Code", "Code.exe"),
            j(pf, "Microsoft VS Code", "Code.exe"),
        ],
    }


def _resolve_candidate(candidate: str) -> Optional[str]:
    if os.path.isabs(candidate):
        return candidate if os.path.isfile(candidate) else None
    return shutil.which(candidate)


def _default_launch(path: str) -> None:
    kwargs = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=False)
    if sys.platform == "win32":
        kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([path], **kwargs)  # list argv, never a shell string


class AppRegistry:
    def __init__(self, data_dir: Path, launcher: Optional[Callable[[str], None]] = None):
        self._launcher = launcher or _default_launch
        self._apps: Dict[str, str] = {}
        if sys.platform == "win32":
            for name, candidates in _windows_defaults().items():
                for candidate in candidates:
                    resolved = _resolve_candidate(candidate)
                    if resolved:
                        self._apps[name] = resolved
                        break
        self._load_config(Path(data_dir) / "apps.json")

    def _load_config(self, path: Path) -> None:
        if not path.exists():
            return
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            logger.warning("Could not read %s; using built-in applications only", path)
            return
        entries = raw.get("applications") if isinstance(raw, dict) else None
        if not isinstance(entries, dict):
            return
        for name, value in entries.items():
            if not isinstance(name, str) or not isinstance(value, str):
                continue
            resolved = _resolve_candidate(os.path.expandvars(value))
            if resolved:
                self._apps[" ".join(name.lower().split())] = resolved
            else:
                logger.warning("Application %r points to a missing file and was skipped", name)

    def names(self) -> List[str]:
        return sorted(self._apps)

    def resolve_name(self, requested: str) -> Optional[str]:
        key = " ".join(str(requested).lower().split())
        key = ALIASES.get(key, key)
        return key if key in self._apps else None

    def launch(self, requested: str) -> str:
        name = self.resolve_name(requested)
        if name is None:
            raise KeyError(requested)
        self._launcher(self._apps[name])
        return name
