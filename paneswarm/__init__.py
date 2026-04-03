"""PaneSwarm — run agents in visible terminal panes."""

from .models import AgentResult, AgentSpec, AgentStatus, BackendType
from .swarm import Swarm, run_agents
from .sync_api import run, SwarmSync

__version__ = "0.1.0"

__all__ = [
    "Swarm",
    "SwarmSync",
    "run",
    "run_agents",
    "AgentResult",
    "AgentSpec",
    "AgentStatus",
    "BackendType",
]
