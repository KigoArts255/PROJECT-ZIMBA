"""Shared types for the controlled tool system."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Type

from pydantic import BaseModel, ConfigDict

from app.config import Settings
from app.memory.store import Store
from app.security.permissions import PathPolicy, PermissionLevel
from app.tools.apps import AppRegistry


class StrictModel(BaseModel):
    """Tool arguments: unknown fields are rejected and strings are trimmed."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class NoArgs(StrictModel):
    pass


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    message: str
    data: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class ToolContext:
    settings: Settings
    paths: PathPolicy
    store: Store
    apps: AppRegistry
    clock: Callable[[], float] = time.time
    # Attached after the API wires the optional services; tools check for None.
    voice: Optional[Any] = None
    battery: Optional[Any] = None


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    level: PermissionLevel
    params: Type[StrictModel]
    handler: Callable[[Any, ToolContext], ToolResult]
    # Optional hooks. precheck raises SecurityError before any confirmation is requested.
    precheck: Optional[Callable[[Any, ToolContext], None]] = None
    describe: Optional[Callable[[Any, ToolContext], str]] = None
