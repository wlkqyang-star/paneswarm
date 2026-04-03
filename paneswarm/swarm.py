"""PaneSwarm — the main API you interact with."""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import Optional

from .backends.base import PaneBackend
from .backends.detect import detect_backend
from .models import AgentResult, AgentSpec, AgentStatus, BackendType


class Swarm:
    """Spawn agents in visible terminal panes and collect results.

    Usage::

        async with Swarm() as s:
            s.add("lint",  "npm run lint")
            s.add("test",  "npm test")
            s.add("build", "npm run build", depends_on=["lint"])
            results = await s.run()
    """

    def __init__(
        self,
        backend: BackendType | str = "auto",
        session_name: str | None = None,
        default_timeout: float | None = None,
        default_cwd: str | None = None,
    ):
        if isinstance(backend, str):
            backend = BackendType(backend.lower())
        self._backend_type = backend
        self._backend: PaneBackend | None = None
        self._session = session_name or f"swarm-{uuid.uuid4().hex[:6]}"
        self._agents: list[AgentSpec] = []
        self._default_timeout = default_timeout
        self._default_cwd = default_cwd

    # ── Context manager ──────────────────────────────────────────────

    async def __aenter__(self) -> Swarm:
        self._backend = await detect_backend(self._backend_type)
        return self

    async def __aexit__(self, *exc) -> None:
        if self._backend:
            await self._backend.cleanup_session(self._session)

    # ── Adding agents ────────────────────────────────────────────────

    def add(
        self,
        name: str,
        command: str | list[str],
        *,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout: float | None = None,
        depends_on: list[str] | None = None,
    ) -> Swarm:
        """Add an agent. Returns self for chaining."""
        self._agents.append(
            AgentSpec(
                name=name,
                command=command,
                cwd=cwd or self._default_cwd,
                env=env,
                timeout=timeout or self._default_timeout,
                depends_on=depends_on,
            )
        )
        return self

    # ── Running ──────────────────────────────────────────────────────

    async def run(self) -> list[AgentResult]:
        """Run all agents respecting dependency order. Returns results."""
        assert self._backend, "Use `async with Swarm() as s:` to initialize."

        results: dict[str, AgentResult] = {}
        pane_map: dict[str, str] = {}  # agent_name -> pane_id

        # Build dependency graph
        ready = [a for a in self._agents if not a.depends_on]
        pending = [a for a in self._agents if a.depends_on]

        async def _spawn_and_wait(spec: AgentSpec) -> AgentResult:
            start = time.monotonic()
            pane_id = await self._backend.create_pane(spec, self._session)
            pane_map[spec.name] = pane_id

            # Build command with optional cwd and env
            parts = []
            if spec.cwd:
                parts.append(f"cd {spec.cwd}")
            if spec.env:
                for k, v in spec.env.items():
                    parts.append(f"export {k}={v}")
            parts.append(spec.command if isinstance(spec.command, str) else " && ".join(spec.command))
            full_cmd = " && ".join(parts)

            await self._backend.send_command(pane_id, full_cmd)
            exit_code = await self._backend.wait_for_exit(pane_id, spec.timeout)
            duration = time.monotonic() - start
            output = await self._backend.capture_output(pane_id)

            if exit_code is None:
                status = AgentStatus.TIMEOUT
            elif exit_code == 0:
                status = AgentStatus.DONE
            else:
                status = AgentStatus.FAILED

            return AgentResult(
                agent_name=spec.name,
                status=status,
                exit_code=exit_code,
                stdout=output,
                duration_seconds=round(duration, 2),
                pane_id=pane_id,
            )

        # Phase 1: run all agents without dependencies in parallel
        if ready:
            phase_results = await asyncio.gather(
                *[_spawn_and_wait(a) for a in ready]
            )
            for r in phase_results:
                results[r.agent_name] = r

        # Phase 2+: run pending agents whose deps are satisfied
        while pending:
            now_ready = []
            still_pending = []
            for a in pending:
                deps_met = all(
                    d in results and results[d].ok
                    for d in (a.depends_on or [])
                )
                deps_failed = any(
                    d in results and not results[d].ok
                    for d in (a.depends_on or [])
                )
                if deps_failed:
                    results[a.name] = AgentResult(
                        agent_name=a.name,
                        status=AgentStatus.KILLED,
                        stdout="Skipped: dependency failed.",
                    )
                elif deps_met:
                    now_ready.append(a)
                else:
                    still_pending.append(a)

            if not now_ready and still_pending:
                # Deadlock — all remaining have unmet deps
                for a in still_pending:
                    results[a.name] = AgentResult(
                        agent_name=a.name,
                        status=AgentStatus.KILLED,
                        stdout="Skipped: dependency deadlock.",
                    )
                break

            phase_results = await asyncio.gather(
                *[_spawn_and_wait(a) for a in now_ready]
            )
            for r in phase_results:
                results[r.agent_name] = r
            pending = still_pending

        return [results[a.name] for a in self._agents if a.name in results]


# ── Convenience function ─────────────────────────────────────────────

async def run_agents(
    agents: dict[str, str | list[str]],
    *,
    backend: str = "auto",
    timeout: float | None = None,
    cwd: str | None = None,
) -> list[AgentResult]:
    """One-liner to run multiple commands in parallel panes.

    Usage::

        results = await run_agents({
            "lint":  "npm run lint",
            "test":  "npm test",
            "build": "npm run build",
        })
    """
    async with Swarm(backend=backend, default_timeout=timeout, default_cwd=cwd) as s:
        for name, cmd in agents.items():
            s.add(name, cmd)
        return await s.run()
