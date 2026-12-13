"""Base provider types (kept separate to avoid circular imports)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Sequence

Messages = List[Dict[str, str]]


class AIProviderError(RuntimeError):
    """The provider could not produce a response."""


class AIProvider(ABC):
    name = "base"

    @abstractmethod
    def generate_response(self, messages: Messages, tools: Optional[Sequence[Dict[str, Any]]] = None) -> str:
        """Return the model raw text reply for the given chat messages."""
