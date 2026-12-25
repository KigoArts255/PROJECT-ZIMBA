"""Application registry. The model can only name an app; it can never supply a path.

On Windows the registry is built from built-in defaults, installed Start Menu / Desktop
shortcuts, the Uninstall registry keys (DisplayIcon executables) and finally data/apps.json.
Only the registry's own trusted paths are ever launched, never model-provided text.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional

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
SKIP_NAME_WORDS = (
    "uninstall", "readme", "read me", "release notes", "documentation", "website",
    "homepage", "license", "repair", "modify",
)
SKIP_REGISTRY_WORDS = (
    "uninstall", "update", "updater", "redistributable", "runtime", "additional runtime",
    "language pack", "driver", "hotfix", "service pack",
)
SKIP_EXE_WORDS = ("setup", "unins", "update", "install", "repair", "crash", "msiexec")


def _normalise(name: str) -> str:
    return " ".join(str(name).lower().split())


def _usable_name(name: str) -> bool:
    low = _normalise(name)
    if not low or len(low) > 80:
        return False
    return not any(word in low for word in SKIP_NAME_WORDS)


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


def _default_scan_dirs() -> List[Path]:
    """Standard, trusted Windows locations where user-launchable shortcuts live."""
    appdata = os.environ.get("APPDATA", "")
    local = os.environ.get("LOCALAPPDATA", "")
    program_data = os.environ.get("ProgramData", r"C:\ProgramData")
    profile = os.environ.get("USERPROFILE", str(Path.home()))
    public = os.environ.get("PUBLIC", r"C:\Users\Public")
    candidates = [
        Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" if appdata else None,
        Path(local) / "Microsoft" / "Windows" / "Start Menu" / "Programs" if local else None,
        Path(program_data) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path(profile) / "Desktop",
        Path(public) / "Desktop",
    ]
    found: List[Path] = []
    seen = set()
    for path in candidates:
        if path is None:
            continue
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved.is_dir() and resolved not in seen:
            seen.add(resolved)
            found.append(resolved)
    return found


def _shortcut_apps(dirs: Iterable[Path]) -> Dict[str, str]:
    """Map app names to .lnk shortcuts in the given trusted directories."""
    apps: Dict[str, str] = {}
    for root in dirs:
        try:
            shortcuts = sorted(Path(root).rglob("*.lnk"))
        except OSError:
            continue
        for shortcut in shortcuts:
            parts = [p.lower() for p in shortcut.parts]
            if "startup" in parts:
                continue  # startup entries are not applications to launch by name
            name = shortcut.stem
            if not _usable_name(name):
                continue
            apps.setdefault(_normalise(name), str(shortcut))
    return apps


def _extract_exe(display_icon: object) -> Optional[str]:
    if not isinstance(display_icon, str) or not display_icon.strip():
        return None
    raw = os.path.expandvars(display_icon.strip())
    if raw.startswith('"'):
        exe = raw[1:].split('"', 1)[0]
    else:
        match = re.match(r"^(.*?\.exe)(?:,|$)", raw, re.I)
        exe = match.group(1) if match else raw.split(",", 1)[0].strip('" ')
    if not exe.lower().endswith(".exe") or not os.path.isabs(exe) or not os.path.isfile(exe):
        return None
    low = Path(exe).name.lower()
    if any(word in low for word in SKIP_EXE_WORDS):
        return None
    return exe


def _registry_apps() -> Dict[str, str]:
    """Installed desktop apps that publish an executable in their Uninstall entry."""
    if os.name != "nt":
        return {}
    try:
        import winreg
    except ImportError:
        return {}
    roots = (
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    )
    apps: Dict[str, str] = {}
    for hive, subkey in roots:
        try:
            key = winreg.OpenKey(hive, subkey)
        except OSError:
            continue
        try:
            index = 0
            while True:
                try:
                    child = winreg.EnumKey(key, index)
                except OSError:
                    break
                index += 1
                try:
                    with winreg.OpenKey(key, child) as item:
                        def value(name: str):
                            try:
                                return winreg.QueryValueEx(item, name)[0]
                            except OSError:
                                return None

                        display_name, display_icon = value("DisplayName"), value("DisplayIcon")
                except OSError:
                    continue
                if not isinstance(display_name, str) or not _usable_name(display_name):
                    continue
                low = _normalise(display_name)
                if any(word in low for word in SKIP_REGISTRY_WORDS):
                    continue
                exe = _extract_exe(display_icon)
                if exe:
                    apps.setdefault(_normalise(display_name), exe)
        finally:
            try:
                winreg.CloseKey(key)
            except OSError:
                pass
    return apps


def _default_launch(path: str) -> None:
    # A shortcut from the trusted Start Menu / Desktop registry is opened by Windows itself.
    # It is never built from model text and no shell command line is assembled.
    if os.name == "nt" and path.lower().endswith(".lnk"):
        os.startfile(path)  # type: ignore[attr-defined]
        return
    kwargs = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=False)
    if sys.platform == "win32":
        kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([path], **kwargs)  # list argv, never a shell string


class AppRegistry:
    def __init__(
        self,
        data_dir: Path,
        launcher: Optional[Callable[[str], None]] = None,
        scan: bool = False,
        scan_dirs: Optional[Iterable[Path]] = None,
    ):
        self._launcher = launcher or _default_launch
        self._apps: Dict[str, str] = {}
        if sys.platform == "win32":
            for name, candidates in _windows_defaults().items():
                for candidate in candidates:
                    resolved = _resolve_candidate(candidate)
                    if resolved:
                        self._apps[name] = resolved
                        break
        if scan:
            directories = list(scan_dirs) if scan_dirs is not None else (_default_scan_dirs() if os.name == "nt" else [])
            for name, path in _shortcut_apps(directories).items():
                self._apps.setdefault(name, path)
            if os.name == "nt":
                for name, path in _registry_apps().items():
                    self._apps.setdefault(name, path)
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
                self._apps[_normalise(name)] = resolved
            else:
                logger.warning("Application %r points to a missing file and was skipped", name)

    def names(self) -> List[str]:
        return sorted(self._apps)

    def resolve_name(self, requested: str) -> Optional[str]:
        key = _normalise(requested)
        if key in self._apps:
            return key
        alias = ALIASES.get(key, key)
        if alias in self._apps:
            return alias
        # Scanned names often include versions or bitness, e.g. "Notepad++ (64-bit x64)".
        matches = [name for name in self._apps if name.startswith(key + " ") or name.startswith(key + " (")]
        if len(matches) == 1:
            return matches[0]
        return None

    def launch(self, requested: str) -> str:
        name = self.resolve_name(requested)
        if name is None:
            raise KeyError(requested)
        self._launcher(self._apps[name])
        return name
