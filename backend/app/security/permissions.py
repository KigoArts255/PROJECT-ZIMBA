"""Permission levels, safe-directory policy, and single-use confirmations."""
from __future__ import annotations

import os
import secrets
import threading
import time
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Tuple


class PermissionLevel(IntEnum):
    READ_ONLY = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class SecurityError(Exception):
    """An action was refused by the security layer."""


def _system_dirs() -> Tuple[Path, ...]:
    found = []
    for var in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData"):
        value = os.environ.get(var)
        if value:
            found.append(Path(value).resolve())
    if os.name != "nt":
        found.extend(Path(p).resolve() for p in ("/etc", "/bin", "/sbin", "/usr", "/boot", "/sys", "/proc", "/dev", "/lib"))
    return tuple(found)


class PathPolicy:
    """Only paths inside configured safe roots are ever touched."""

    def __init__(self, roots: Iterable[Path]):
        resolved = tuple(Path(r).expanduser().resolve() for r in roots)
        if not resolved:
            raise SecurityError("At least one safe directory is required")
        blocked = _system_dirs()
        for root in resolved:
            if root.parent == root:
                raise SecurityError(f"A filesystem root cannot be a safe directory: {root}")
            for system in blocked:
                if root == system or system in root.parents:
                    raise SecurityError(f"System directories cannot be safe directories: {root}")
        self.roots = resolved

    def resolve(self, raw: Any) -> Path:
        if not isinstance(raw, str) or not raw.strip() or "\x00" in raw:
            raise SecurityError("Invalid path")
        candidate = Path(raw.strip()).expanduser()
        if not candidate.is_absolute():
            candidate = self.roots[0] / candidate
        resolved = candidate.resolve()
        if not any(resolved == root or root in resolved.parents for root in self.roots):
            raise SecurityError("That location is outside the folders ZIMBA is allowed to use")
        return resolved

    def is_root(self, path: Path) -> bool:
        return path in self.roots


@dataclass(frozen=True)
class PendingAction:
    token: str
    tool: str
    arguments: Dict[str, Any]
    description: str
    expires_at: float
    level: int = 0
    voice_confirm: bool = False


class ConfirmationStore:
    """Holds high-risk actions until the user explicitly approves them once."""

    MAX_PENDING = 50

    def __init__(self, ttl_seconds: int = 120, clock: Callable[[], float] = time.monotonic):
        self.ttl = ttl_seconds
        self._clock = clock
        self._items: Dict[str, PendingAction] = {}
        self._lock = threading.Lock()

    def _purge(self) -> None:
        now = self._clock()
        for token in [t for t, item in self._items.items() if item.expires_at <= now]:
            del self._items[token]

    def create(
        self,
        tool: str,
        arguments: Dict[str, Any],
        description: str,
        level: int = 0,
        voice_confirm: bool = False,
    ) -> PendingAction:
        with self._lock:
            self._purge()
            if len(self._items) >= self.MAX_PENDING:
                raise SecurityError("Too many actions are waiting for confirmation")
            item = PendingAction(
                token=secrets.token_urlsafe(16),
                tool=tool,
                arguments=dict(arguments),
                description=description,
                expires_at=self._clock() + self.ttl,
                level=int(level),
                voice_confirm=bool(voice_confirm),
            )
            self._items[item.token] = item
            return item

    def take(self, token: Any) -> PendingAction:
        if not isinstance(token, str):
            raise SecurityError("This confirmation is unknown, expired, or was already used")
        with self._lock:
            self._purge()
            item = self._items.pop(token, None)
        if item is None:
            raise SecurityError("This confirmation is unknown, expired, or was already used")
        return item

    def peek(self, token: Any) -> PendingAction:
        """Look at a pending action without consuming it."""
        if not isinstance(token, str):
            raise SecurityError("This confirmation is unknown, expired, or was already used")
        with self._lock:
            self._purge()
            item = self._items.get(token)
        if item is None:
            raise SecurityError("This confirmation is unknown, expired, or was already used")
        return item

    def latest(self, voice_confirm: Any = None) -> PendingAction:
        """The most recently created unexpired pending action (optionally filtered)."""
        with self._lock:
            self._purge()
            items = list(self._items.values())
        if voice_confirm is not None:
            items = [item for item in items if item.voice_confirm == bool(voice_confirm)]
        return items[-1] if items else None
