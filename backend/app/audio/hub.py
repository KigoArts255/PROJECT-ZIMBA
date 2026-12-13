"""A small in-memory event feed. The voice service publishes; the browser page long-polls."""
from __future__ import annotations

import threading
import time
from typing import Any, Dict, List, Tuple


class EventHub:
    def __init__(self, keep: int = 200, replay_seconds: float = 20.0) -> None:
        self._events: List[Dict[str, Any]] = []
        self._seq = 0
        self._keep = keep
        self._replay_seconds = replay_seconds
        self._cond = threading.Condition()
        self._last_poll = 0.0

    def publish(self, kind: str, **data: Any) -> int:
        with self._cond:
            self._seq += 1
            self._events.append({"seq": self._seq, "type": kind, "ts": time.time(), **data})
            del self._events[: max(0, len(self._events) - self._keep)]
            self._cond.notify_all()
            return self._seq

    def wait(self, after: int, timeout: float) -> Tuple[List[Dict[str, Any]], int]:
        """Events newer than `after`. Blocks up to `timeout` seconds if there are none yet."""
        deadline = time.monotonic() + max(0.0, timeout)
        with self._cond:
            while True:
                fresh = [e for e in self._events if e["seq"] > after]
                if fresh or timeout <= 0:
                    return fresh, self._seq
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return [], self._seq
                self._cond.wait(remaining)

    def replay_from(self) -> int:
        """Sequence number a page that has just opened should poll from, so it still sees the wake
        and the first command that arrived while it was loading."""
        cutoff = time.time() - self._replay_seconds
        with self._cond:
            for event in self._events:
                if event["ts"] >= cutoff:
                    return event["seq"] - 1
            return self._seq

    def touch(self) -> None:
        self._last_poll = time.monotonic()

    def seconds_since_poll(self) -> float:
        if not self._last_poll:
            return float("inf")
        return time.monotonic() - self._last_poll
