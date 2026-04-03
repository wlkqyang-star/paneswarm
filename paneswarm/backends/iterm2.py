"""iTerm2 backend — macOS only, uses it2 CLI or AppleScript."""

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


_DONE_MARKER = "/tmp/paneswarm_iterm_{uid}.done"


class ITermBackend(PaneBackend):
    """iTerm2-based pane management via it2 CLI."""

    def __init__(self):
        self._pane_uids: dict[str, str] = {}  # pane_id -> uid for done markers

    def name(self) -> str:
        return "iterm2"

    async def is_available(self) -> bool:
        # Check TERM_PROGRAM and it2 CLI
        code, _, _ = await _run("command -v it2")
        if code != 0:
            return False
        # Verify it2 can actually reach iTerm2
        code, _, _ = await _run("it2 session list 2>/dev/null")
        return code == 0

    async def create_pane(self, spec: AgentSpec, session_name: str) -> str:
        _, stdout, _ = await _run("it2 session split --vertical", check=True)
        # Parse: "Created new pane: <session-id>"
        pane_id = stdout.strip()
        if ":" in pane_id:
            pane_id = pane_id.split(":")[-1].strip()
        uid = uuid.uuid4().hex[:8]
        self._pane_uids[pane_id] = uid
        return pane_id

    async def send_command(self, pane_id: str, command: str) -> None:
        uid = self._pane_uids.get(pane_id, pane_id.replace("-", "")[:8])
        done_file = _DONE_MARKER.format(uid=uid)
        wrapped = f"{{ {command} ; }} ; echo $? > {done_file}"
        await _run(f"it2 session send -s {shlex.quote(pane_id)} {shlex.quote(wrapped)}")

    async def is_alive(self, pane_id: str) -> bool:
        uid = self._pane_uids.get(pane_id, pane_id.replace("-", "")[:8])
        done_file = _DONE_MARKER.format(uid=uid)
        code, _, _ = await _run(f"test -f {done_file}")
        return code != 0

    async def kill_pane(self, pane_id: str) -> None:
        await _run(f"it2 session close -s {shlex.quote(pane_id)}")
        uid = self._pane_uids.get(pane_id, pane_id.replace("-", "")[:8])
        done_file = _DONE_MARKER.format(uid=uid)
        await _run(f"rm -f {done_file}")

    async def capture_output(self, pane_id: str) -> str:
        _, stdout, _ = await _run(
            f"it2 session capture -s {shlex.quote(pane_id)}"
        )
        return stdout

    async def wait_for_exit(self, pane_id: str, timeout: float | None = None) -> int | None:
        uid = self._pane_uids.get(pane_id, pane_id.replace("-", "")[:8])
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
        await _run("rm -f /tmp/paneswarm_iterm_*.done")
