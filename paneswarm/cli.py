"""CLI entry point: `paneswarm run`."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from .models import BackendType
from .swarm import Swarm


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="paneswarm",
        description="Run commands in parallel terminal panes.",
    )
    sub = parser.add_subparsers(dest="command")

    # ── run ───────────────────────────────────────────────────────
    run_p = sub.add_parser("run", help="Run agents from CLI or a JSON file.")
    run_p.add_argument(
        "agents",
        nargs="*",
        help='Agents as "name=command" pairs. Example: lint="npm run lint" test="npm test"',
    )
    run_p.add_argument(
        "-f", "--file",
        help="JSON file with agents. Format: {\"name\": \"command\", ...}",
    )
    run_p.add_argument(
        "-b", "--backend",
        default="auto",
        choices=["auto", "tmux", "iterm2", "zellij"],
    )
    run_p.add_argument("-t", "--timeout", type=float, default=None)
    run_p.add_argument("-c", "--cwd", default=None)
    run_p.add_argument("--json", action="store_true", help="Output results as JSON.")

    # ── detect ────────────────────────────────────────────────────
    sub.add_parser("detect", help="Detect available terminal backends.")

    args = parser.parse_args()

    if args.command == "detect":
        asyncio.run(_detect())
    elif args.command == "run":
        agents = _parse_agents(args)
        if not agents:
            run_p.print_help()
            sys.exit(1)
        results = asyncio.run(_run(agents, args))
        if args.json:
            print(json.dumps([
                {
                    "name": r.agent_name,
                    "status": r.status.value,
                    "exit_code": r.exit_code,
                    "duration": r.duration_seconds,
                }
                for r in results
            ], indent=2))
        else:
            _print_table(results)
        # Exit with non-zero if any agent failed
        if any(not r.ok for r in results):
            sys.exit(1)
    else:
        parser.print_help()


def _parse_agents(args) -> dict[str, str]:
    agents = {}
    if args.file:
        with open(args.file) as f:
            agents = json.load(f)
    for pair in (args.agents or []):
        if "=" in pair:
            name, cmd = pair.split("=", 1)
            agents[name] = cmd
    return agents


async def _run(agents: dict[str, str], args) -> list:
    async with Swarm(
        backend=args.backend,
        default_timeout=args.timeout,
        default_cwd=args.cwd,
    ) as s:
        for name, cmd in agents.items():
            s.add(name, cmd)
        return await s.run()


async def _detect():
    from .backends.tmux import TmuxBackend
    from .backends.iterm2 import ITermBackend
    from .backends.zellij import ZellijBackend

    backends = [TmuxBackend(), ITermBackend(), ZellijBackend()]
    print("Available backends:")
    for b in backends:
        avail = await b.is_available()
        mark = "OK" if avail else "--"
        print(f"  [{mark}] {b.name()}")


def _print_table(results):
    print()
    print(f"  {'Agent':<20} {'Status':<10} {'Exit':<6} {'Time':>8}")
    print(f"  {'─'*20} {'─'*10} {'─'*6} {'─'*8}")
    for r in results:
        status = r.status.value.upper()
        exit_code = str(r.exit_code) if r.exit_code is not None else "-"
        duration = f"{r.duration_seconds:.1f}s"
        print(f"  {r.agent_name:<20} {status:<10} {exit_code:<6} {duration:>8}")
    print()


if __name__ == "__main__":
    main()
