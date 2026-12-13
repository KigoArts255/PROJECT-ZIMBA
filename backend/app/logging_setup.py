"""Structured file logging: application, security, tool execution, errors."""
from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path

_FMT = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")


def _attach(logger_name: str, path: Path, level: int) -> None:
    logger = logging.getLogger(logger_name)
    for handler in logger.handlers:
        if getattr(handler, "baseFilename", None) == str(path):
            return
    handler = logging.handlers.RotatingFileHandler(
        path, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setLevel(level)
    handler.setFormatter(_FMT)
    logger.addHandler(handler)


def setup_logging(logs_dir: Path, level: str = "INFO") -> None:
    logs_dir.mkdir(parents=True, exist_ok=True)
    numeric = getattr(logging, level.upper(), logging.INFO)
    root = logging.getLogger("zimba")
    root.setLevel(numeric)
    _attach("zimba", logs_dir / "application.log", numeric)
    _attach("zimba", logs_dir / "errors.log", logging.ERROR)
    _attach("zimba.security", logs_dir / "security.log", numeric)
    _attach("zimba.tools", logs_dir / "tool_execution.log", numeric)


def teardown_logging() -> None:
    for name in ("zimba", "zimba.security", "zimba.tools"):
        logger = logging.getLogger(name)
        for handler in list(logger.handlers):
            handler.close()
            logger.removeHandler(handler)
