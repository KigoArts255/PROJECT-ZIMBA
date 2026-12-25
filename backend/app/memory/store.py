"""SQLite persistence: conversations, explicit memories, reminders, audit log."""
from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Iterator, List, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id),
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, id);
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message TEXT NOT NULL,
    due_at REAL NOT NULL,
    delivered INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reminders_due ON reminders(delivered, due_at);
CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    event TEXT NOT NULL,
    tool TEXT NOT NULL,
    level INTEGER,
    status TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calendar_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    start_at REAL NOT NULL,
    duration_minutes INTEGER NOT NULL DEFAULT 60,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_calendar_start ON calendar_events(start_at);
"""


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.path), timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA journal_mode = WAL")
            yield conn
        finally:
            conn.close()

    # conversations -------------------------------------------------------
    def create_conversation(self) -> int:
        with self._conn() as conn:
            return conn.execute("INSERT INTO conversations(created_at) VALUES (?)", (time.time(),)).lastrowid

    def conversation_exists(self, conversation_id: int) -> bool:
        with self._conn() as conn:
            row = conn.execute("SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
        return row is not None

    def add_message(self, conversation_id: int, role: str, content: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO messages(conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (conversation_id, role, content, time.time()),
            )

    def get_messages(self, conversation_id: int, limit: int = 12) -> List[Dict[str, str]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT role, content FROM (SELECT id, role, content FROM messages "
                "WHERE conversation_id = ? ORDER BY id DESC LIMIT ?) ORDER BY id ASC",
                (conversation_id, limit),
            ).fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in rows]

    # memories ------------------------------------------------------------
    def add_memory(self, text: str) -> int:
        with self._conn() as conn:
            return conn.execute("INSERT INTO memories(text, created_at) VALUES (?, ?)", (text, time.time())).lastrowid

    def list_memories(self, limit: int = 100) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute("SELECT id, text FROM memories ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"id": r["id"], "text": r["text"]} for r in rows]

    def delete_memory(self, memory_id: int) -> bool:
        with self._conn() as conn:
            return conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,)).rowcount > 0

    # reminders -----------------------------------------------------------
    def add_reminder(self, message: str, due_at: float) -> int:
        with self._conn() as conn:
            return conn.execute(
                "INSERT INTO reminders(message, due_at, delivered, created_at) VALUES (?, ?, 0, ?)",
                (message, due_at, time.time()),
            ).lastrowid

    def due_reminders(self, now: Optional[float] = None) -> List[Dict]:
        """Return reminders that are due and mark them delivered, atomically."""
        now = time.time() if now is None else now
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                rows = conn.execute(
                    "SELECT id, message, due_at FROM reminders WHERE delivered = 0 AND due_at <= ? ORDER BY due_at",
                    (now,),
                ).fetchall()
                conn.executemany("UPDATE reminders SET delivered = 1 WHERE id = ?", [(r["id"],) for r in rows])
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise
        return [{"id": r["id"], "message": r["message"], "due_at": r["due_at"]} for r in rows]

    def scheduled_reminders(self, limit: int = 50) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, message, due_at, delivered FROM reminders ORDER BY due_at ASC LIMIT ?",
                (max(1, limit),),
            ).fetchall()
        return [dict(r) for r in rows]

    # calendar ------------------------------------------------------------
    def add_event(self, title: str, start_at: float, duration_minutes: int = 60) -> int:
        with self._conn() as conn:
            return conn.execute(
                "INSERT INTO calendar_events(title, start_at, duration_minutes, created_at) VALUES (?, ?, ?, ?)",
                (title, float(start_at), int(duration_minutes), time.time()),
            ).lastrowid

    def list_events(self, start_at: float, end_at: float, limit: int = 20) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, title, start_at, duration_minutes FROM calendar_events "
                "WHERE start_at >= ? AND start_at <= ? ORDER BY start_at ASC LIMIT ?",
                (float(start_at), float(end_at), max(1, limit)),
            ).fetchall()
        return [dict(r) for r in rows]

    # audit ---------------------------------------------------------------
    def add_audit(self, event: str, tool: str, level: Optional[int], status: str, payload: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO audit_logs(created_at, event, tool, level, status, payload) VALUES (?, ?, ?, ?, ?, ?)",
                (time.time(), event, tool, level, status, payload),
            )

    def list_audit(self, limit: int = 100) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, created_at, event, tool, level, status, payload FROM audit_logs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
