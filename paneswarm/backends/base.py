"""Abstract base class for terminal backends."""

from __future__ import annotations

import abc
from typing import Optional

from ..models import AgentResult, AgentSpec


class PaneBackend(abc.ABC):
    """Abstract interface for terminal multiplexer backends."""

    @abc.abstractmethod
    def name(self) -> str:
        ...

    @abc.abstractmethod
    async def is_available(self) -> bool:
        ...

    @abc.abstractmethod
    async def create_pane(self, spec: AgentSpec, session_name: str) -> str:
        """Create a new pane and return its pane_id."""
        ...

    @abc.abstractmethod
    async def send_command(self, pane_id: str, command: str) -> None:
        ...

    @abc.abstractmethod
    async def is_alive(self, pane_id: str) -> bool:
        ...

    @abc.abstractmethod
    async def kill_pane(self, pane_id: str) -> None:
        ...

    @abc.abstractmethod
    async def capture_output(self, pane_id: str) -> str:
        ...

    @abc.abstractmethod
    async def wait_for_exit(self, pane_id: str, timeout: float | None = None) -> int | None:
        """Wait for the command in the pane to finish. Returns exit code or None on timeout."""
        ...

    @abc.abstractmethod
    async def cleanup_session(self, session_name: str) -> None:
        ...
