"""Audit trail with secret redaction. Never records credentials."""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

SENSITIVE_KEY = re.compile(r"pass(word|code)?|secret|token|api[_-]?key|authorization|credential", re.I)
SECRET_VALUE = re.compile(
    r"(sk-[A-Za-z0-9_\-]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._\-]{16,})"
)
MAX_VALUE_CHARS = 500


def redact(value: Any, depth: int = 0) -> Any:
    if depth > 5:
        return "..."
    if isinstance(value, dict):
        return {
            str(k): ("***" if SENSITIVE_KEY.search(str(k)) else redact(v, depth + 1))
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(v, depth + 1) for v in value[:50]]
    if isinstance(value, str):
        text = SECRET_VALUE.sub("***", value)
        return text if len(text) <= MAX_VALUE_CHARS else text[:MAX_VALUE_CHARS] + "..."
    return value


class AuditLogger:
    def __init__(self, store: Any):
        self._store = store
        self._tools_log = logging.getLogger("zimba.tools")
        self._security_log = logging.getLogger("zimba.security")

    def record(
        self,
        event: str,
        tool: str,
        level: Optional[int],
        arguments: Any,
        status: str,
        message: str,
    ) -> None:
        payload = {"arguments": redact(arguments), "message": redact(message)}
        try:
            self._store.add_audit(event, tool, level, status, json.dumps(payload, default=str))
        except Exception:  # an audit failure must be visible, but must not hide the result
            logging.getLogger("zimba").exception("Failed to write audit record")
        line = f"event={event} tool={tool} level={level} status={status} payload={json.dumps(payload, default=str)}"
        if status in ("denied", "unknown_tool", "invalid", "confirmation_required", "cancelled"):
            self._security_log.warning(line)
        self._tools_log.info(line)
