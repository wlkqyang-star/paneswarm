"""Core data models for PaneSwarm."""

from __future__ import annotations

import enum
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


class AgentStatus(enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    TIMEOUT = "timeout"
    KILLED = "killed"


class BackendType(enum.Enum):
    TMUX = "tmux"
    ITERM2 = "iterm2"
    ZELLIJ = "zellij"
    AUTO = "auto"


@dataclass
class AgentResult:
    """Result returned by an agent after execution."""
    agent_name: str
    status: AgentStatus
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    duration_seconds: float = 0.0
    pane_id: str = ""

    @property
    def ok(self) -> bool:
        return self.status == AgentStatus.DONE and self.exit_code == 0


@dataclass
class AgentSpec:
    """Specification for an agent to be spawned."""
    name: str
    command: str | list[str]
    cwd: str | None = None
    env: dict[str, str] | None = None
    timeout: float | None = None
    color: str | None = None
    on_output: Callable[[str], None] | None = None
    depends_on: list[str] | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    def __post_init__(self):
        if isinstance(self.command, list):
            self.command = " && ".join(self.command)
