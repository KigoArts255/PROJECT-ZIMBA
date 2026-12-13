"""The only path from AI output to a computer action.

Request -> schema validation -> permission check -> confirmation (if required)
-> controlled execution -> audit.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from pydantic import ValidationError

from app.config import Settings
from app.memory.store import Store
from app.security.audit import AuditLogger
from app.security.permissions import ConfirmationStore, PathPolicy, PermissionLevel, SecurityError
from app.tools.apps import AppRegistry
from app.tools.base import Tool, ToolContext
from app.tools.builtin import build_tools

logger = logging.getLogger("zimba.manager")


@dataclass
class Outcome:
    tool: str
    status: str  # ok | failed | invalid | denied | unknown_tool | confirmation_required | cancelled
    message: str
    level: Optional[int] = None
    data: Optional[Dict[str, Any]] = None
    confirmation_token: Optional[str] = None
    expires_in: Optional[int] = None

    def as_dict(self) -> Dict[str, Any]:
        return {
            "tool": self.tool,
            "status": self.status,
            "message": self.message,
            "level": self.level,
            "data": self.data,
            "confirmation_token": self.confirmation_token,
            "expires_in": self.expires_in,
        }


def _validation_message(exc: ValidationError) -> str:
    parts = []
    for err in exc.errors()[:5]:
        field = ".".join(str(p) for p in err.get("loc", ())) or "arguments"
        parts.append(f"{field}: {err.get('msg', 'invalid')}")
    return "Invalid arguments - " + "; ".join(parts)


class ToolManager:
    def __init__(
        self,
        settings: Settings,
        store: Store,
        audit: AuditLogger,
        apps: AppRegistry,
        confirmations: Optional[ConfirmationStore] = None,
        tools: Optional[Dict[str, Tool]] = None,
        paths: Optional[PathPolicy] = None,
    ):
        self.settings = settings
        self.audit = audit
        self.tools = tools if tools is not None else build_tools()
        self.confirmations = confirmations or ConfirmationStore(settings.confirmation_ttl_seconds)
        self.ctx = ToolContext(
            settings=settings,
            paths=paths or PathPolicy(settings.safe_dirs),
            store=store,
            apps=apps,
        )

    # -- introspection -----------------------------------------------------
    def specs(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "level": int(t.level),
                "parameters": t.params.model_json_schema().get("properties", {}),
            }
            for t in self.tools.values()
        ]

    # -- execution ---------------------------------------------------------
    def execute(self, name: Any, arguments: Any) -> Outcome:
        tool = self.tools.get(name) if isinstance(name, str) else None
        if tool is None:
            label = name if isinstance(name, str) else "?"
            outcome = Outcome(str(label)[:64], "unknown_tool", "I don't have a tool with that name.")
            self.audit.record("tool_request", outcome.tool, None, arguments, outcome.status, outcome.message)
            return outcome
        level = int(tool.level)
        if arguments is None:
            arguments = {}
        if not isinstance(arguments, dict):
            return self._finish("tool_request", tool, arguments, Outcome(tool.name, "invalid", "Arguments must be an object.", level))
        try:
            params = tool.params.model_validate(arguments)
        except ValidationError as exc:
            return self._finish("tool_request", tool, arguments, Outcome(tool.name, "invalid", _validation_message(exc), level))
        if level > self.settings.max_permission_level:
            return self._finish(
                "tool_request", tool, arguments,
                Outcome(tool.name, "denied", "That action is above the permission level configured for ZIMBA.", level),
            )
        try:
            if tool.precheck:
                tool.precheck(params, self.ctx)
        except SecurityError as exc:
            return self._finish("tool_request", tool, arguments, Outcome(tool.name, "denied", str(exc), level))
        if tool.level >= PermissionLevel.HIGH:
            try:
                description = tool.describe(params, self.ctx) if tool.describe else f"Run {tool.name}"
                pending = self.confirmations.create(tool.name, params.model_dump(), description)
            except SecurityError as exc:
                return self._finish("tool_request", tool, arguments, Outcome(tool.name, "denied", str(exc), level))
            return self._finish(
                "confirmation_requested", tool, arguments,
                Outcome(
                    tool.name, "confirmation_required", description, level,
                    confirmation_token=pending.token, expires_in=self.confirmations.ttl,
                ),
            )
        return self._run(tool, params, arguments, "tool_execution")

    def confirm(self, token: Any, approve: bool) -> Outcome:
        """Resolve a pending high-risk action. Raises SecurityError for bad/expired tokens."""
        pending = self.confirmations.take(token)
        tool = self.tools.get(pending.tool)
        if tool is None:
            raise SecurityError("The tool for this confirmation no longer exists")
        if not approve:
            return self._finish(
                "confirmation_resolved", tool, pending.arguments,
                Outcome(tool.name, "cancelled", "Cancelled. Nothing was changed.", int(tool.level)),
            )
        try:
            params = tool.params.model_validate(pending.arguments)
        except ValidationError as exc:
            return self._finish("tool_execution", tool, pending.arguments, Outcome(tool.name, "invalid", _validation_message(exc), int(tool.level)))
        return self._run(tool, params, pending.arguments, "tool_execution_confirmed")

    def _run(self, tool: Tool, params: Any, raw_args: Any, event: str) -> Outcome:
        level = int(tool.level)
        try:
            result = tool.handler(params, self.ctx)
        except SecurityError as exc:
            return self._finish(event, tool, raw_args, Outcome(tool.name, "denied", str(exc), level))
        except Exception:
            logger.exception("Tool %s crashed", tool.name)
            return self._finish(
                event, tool, raw_args,
                Outcome(tool.name, "failed", f"Something went wrong while running {tool.name}. Details are in the error log.", level),
            )
        status = "ok" if result.ok else "failed"
        return self._finish(event, tool, raw_args, Outcome(tool.name, status, result.message, level, result.data))

    def _finish(self, event: str, tool: Tool, raw_args: Any, outcome: Outcome) -> Outcome:
        self.audit.record(event, tool.name, int(tool.level), raw_args, outcome.status, outcome.message)
        return outcome
