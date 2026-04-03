"""Tmux backend — the primary and most portable backend."""

from __future__ import annotations

import asyncio
import shlex
import time
from typing import Optional

from .base import PaneBackend
from ..models import AgentSpec


async def _run(cmd: str, check: bool = False) -> tuple[int, str, str]:
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if check and proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {cmd}\n{stderr.decode()}")
    return proc.returncode, stdout.decode().strip(), stderr.decode().strip()


# Sentinel file pattern used to detect command completion and capture exit code.
_DONE_MARKER = "/tmp/paneswarm_{pane_id}.done"


class TmuxBackend(PaneBackend):
    """Tmux-based pane management."""

    def name(self) -> str:
        return "tmux"

    async def is_available(self) -> bool:
        code, _, _ = await _run("command -v tmux")
        return code == 0

    async def create_pane(self, spec: AgentSpec, session_name: str) -> str:
        # Check if the session already exists
        code, _, _ = await _run(f"tmux has-session -t {shlex.quote(session_name)} 2>/dev/null")
        if code != 0:
            # Create a new detached session with the first pane
            await _run(
                f"tmux new-session -d -s {shlex.quote(session_name)} "
                f"-x 200 -y 50",
                check=True,
            )
            # The first pane is created with the session
            _, pane_id, _ = await _run(
                f"tmux list-panes -t {shlex.quote(session_name)} -F '#{{pane_id}}'",
                check=True,
            )
            pane_id = pane_id.strip().split("\n")[0]
        else:
            # Split an existing pane
            _, pane_id, _ = await _run(
                f"tmux split-window -t {shlex.quote(session_name)} -P -F '#{{pane_id}}'",
                check=True,
            )
            pane_id = pane_id.strip()
            # Re-layout evenly
            await _run(f"tmux select-layout -t {shlex.quote(session_name)} tiled")

        # Set pane title
        await _run(f"tmux select-pane -t {pane_id} -T {shlex.quote(spec.name)}")

        return pane_id

    async def send_command(self, pane_id: str, command: str) -> None:
        done_file = _DONE_MARKER.format(pane_id=pane_id.replace("%", ""))
        # Wrap the user command so we can detect completion and capture exit code
        wrapped = (
            f"{{ {command} ; }} ; echo $? > {done_file}"
        )
        await _run(f"tmux send-keys -t {pane_id} {shlex.quote(wrapped)} Enter")

    async def is_alive(self, pane_id: str) -> bool:
        done_file = _DONE_MARKER.format(pane_id=pane_id.replace("%", ""))
        code, _, _ = await _run(f"test -f {done_file}")
        # If done file does NOT exist, the command is still alive
        return code != 0

    async def kill_pane(self, pane_id: str) -> None:
        await _run(f"tmux kill-pane -t {pane_id}")
        # Clean up done marker
        done_file = _DONE_MARKER.format(pane_id=pane_id.replace("%", ""))
        await _run(f"rm -f {done_file}")

    async def capture_output(self, pane_id: str) -> str:
        _, stdout, _ = await _run(
            f"tmux capture-pane -t {pane_id} -p -S -500"
        )
        return stdout

    async def wait_for_exit(self, pane_id: str, timeout: float | None = None) -> int | None:
        done_file = _DONE_MARKER.format(pane_id=pane_id.replace("%", ""))
        start = time.monotonic()
        while True:
            code, stdout, _ = await _run(f"cat {done_file} 2>/dev/null")
            if code == 0 and stdout.strip().isdigit():
                return int(stdout.strip())
            if timeout and (time.monotonic() - start) > timeout:
                return None
            await asyncio.sleep(0.5)

    async def cleanup_session(self, session_name: str) -> None:
        # Clean up all done markers
        await _run("rm -f /tmp/paneswarm_*.done")
        await _run(f"tmux kill-session -t {shlex.quote(session_name)} 2>/dev/null")
