"""Zellij backend — modern terminal multiplexer with native pane naming."""

from __future__ import annotations

import asyncio
import shlex
import time
import uuid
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


_DONE_MARKER = "/tmp/paneswarm_zellij_{uid}.done"


class ZellijBackend(PaneBackend):
    """Zellij-based pane management."""

    def __init__(self):
        self._pane_uids: dict[str, str] = {}

    def name(self) -> str:
        return "zellij"

    async def is_available(self) -> bool:
        code, _, _ = await _run("command -v zellij")
        return code == 0

    async def create_pane(self, spec: AgentSpec, session_name: str) -> str:
        # Check if session exists, otherwise create it
        code, _, _ = await _run(f"zellij list-sessions 2>/dev/null | grep -q {shlex.quote(session_name)}")
        if code != 0:
            await _run(
                f"zellij -s {shlex.quote(session_name)} --new-pane",
                check=False,
            )

        uid = uuid.uuid4().hex[:8]
        pane_name = f"{spec.name}_{uid}"
        self._pane_uids[pane_name] = uid

        # Create a new pane with a name
        await _run(
            f"zellij action new-pane --name {shlex.quote(pane_name)} --direction right",
        )
        return pane_name

    async def send_command(self, pane_id: str, command: str) -> None:
        uid = self._pane_uids.get(pane_id, pane_id[-8:])
        done_file = _DONE_MARKER.format(uid=uid)
        wrapped = f"{{ {command} ; }} ; echo $? > {done_file}"
        await _run(
            f"zellij action write-chars --pane-name {shlex.quote(pane_id)} {shlex.quote(wrapped)}"
        )
        await _run(f"zellij action write --pane-name {shlex.quote(pane_id)} 10")  # Enter key

    async def is_alive(self, pane_id: str) -> bool:
        uid = self._pane_uids.get(pane_id, pane_id[-8:])
        done_file = _DONE_MARKER.format(uid=uid)
        code, _, _ = await _run(f"test -f {done_file}")
        return code != 0

    async def kill_pane(self, pane_id: str) -> None:
        await _run(f"zellij action close-pane --pane-name {shlex.quote(pane_id)}")
        uid = self._pane_uids.get(pane_id, pane_id[-8:])
        done_file = _DONE_MARKER.format(uid=uid)
        await _run(f"rm -f {done_file}")

    async def capture_output(self, pane_id: str) -> str:
        _, stdout, _ = await _run(
            f"zellij action dump-pane --pane-name {shlex.quote(pane_id)}"
        )
        return stdout

    async def wait_for_exit(self, pane_id: str, timeout: float | None = None) -> int | None:
        uid = self._pane_uids.get(pane_id, pane_id[-8:])
        done_file = _DONE_MARKER.format(uid=uid)
        start = time.monotonic()
        while True:
            code, stdout, _ = await _run(f"cat {done_file} 2>/dev/null")
            if code == 0 and stdout.strip().isdigit():
                return int(stdout.strip())
            if timeout and (time.monotonic() - start) > timeout:
                return None
            await asyncio.sleep(0.5)

    async def cleanup_session(self, session_name: str) -> None:
        await _run("rm -f /tmp/paneswarm_zellij_*.done")
        await _run(f"zellij kill-session {shlex.quote(session_name)} 2>/dev/null")
