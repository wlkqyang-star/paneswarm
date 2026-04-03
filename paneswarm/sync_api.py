"""Synchronous wrappers — for people who don't want to deal with async."""

from __future__ import annotations

import asyncio
from typing import Optional

from .models import AgentResult
from .swarm import Swarm, run_agents as _async_run_agents


def run(
    agents: dict[str, str | list[str]],
    *,
    backend: str = "auto",
    timeout: float | None = None,
    cwd: str | None = None,
) -> list[AgentResult]:
    """Run commands in parallel terminal panes. Blocking call.

    Usage::

        import paneswarm

        results = paneswarm.run({
            "lint":  "npm run lint",
            "test":  "npm test",
            "build": "npm run build",
        })

        for r in results:
            print(f"{r.agent_name}: {'OK' if r.ok else 'FAIL'}")
    """
    return asyncio.run(
        _async_run_agents(agents, backend=backend, timeout=timeout, cwd=cwd)
    )


class SwarmSync:
    """Synchronous version of Swarm with dependency support.

    Usage::

        from paneswarm import SwarmSync

        with SwarmSync() as s:
            s.add("lint",  "npm run lint")
            s.add("test",  "npm test")
            s.add("build", "npm run build", depends_on=["lint", "test"])
            results = s.run()
    """

    def __init__(
        self,
        backend: str = "auto",
        session_name: str | None = None,
        default_timeout: float | None = None,
        default_cwd: str | None = None,
    ):
        self._swarm = Swarm(
            backend=backend,
            session_name=session_name,
            default_timeout=default_timeout,
            default_cwd=default_cwd,
        )
        self._loop: asyncio.AbstractEventLoop | None = None

    def __enter__(self) -> SwarmSync:
        self._loop = asyncio.new_event_loop()
        self._loop.run_until_complete(self._swarm.__aenter__())
        return self

    def __exit__(self, *exc) -> None:
        if self._loop:
            self._loop.run_until_complete(self._swarm.__aexit__(*exc))
            self._loop.close()

    def add(
        self,
        name: str,
        command: str | list[str],
        *,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout: float | None = None,
        depends_on: list[str] | None = None,
    ) -> SwarmSync:
        self._swarm.add(
            name, command, cwd=cwd, env=env,
            timeout=timeout, depends_on=depends_on,
        )
        return self

    def run(self) -> list[AgentResult]:
        assert self._loop, "Use `with SwarmSync() as s:` to initialize."
        return self._loop.run_until_complete(self._swarm.run())
