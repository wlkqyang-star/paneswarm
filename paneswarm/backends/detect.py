"""Auto-detect the best available terminal backend."""

from __future__ import annotations

import os

from .base import PaneBackend
from .tmux import TmuxBackend
from .iterm2 import ITermBackend
from .zellij import ZellijBackend
from ..models import BackendType


async def detect_backend(preferred: BackendType = BackendType.AUTO) -> PaneBackend:
    """Detect and return the best available backend.

    Priority order:
    1. If user explicitly chose one, use it (raise if unavailable).
    2. AUTO: iTerm2 (if on macOS in iTerm) > Tmux > Zellij > error.
    """
    if preferred != BackendType.AUTO:
        backend = _make(preferred)
        if not await backend.is_available():
            raise RuntimeError(
                f"{preferred.value} is not available on this system. "
                f"Please install it or use --backend auto."
            )
        return backend

    # Auto-detect
    candidates: list[PaneBackend] = []

    # Prefer iTerm2 if we're inside it
    if os.environ.get("TERM_PROGRAM") == "iTerm.app" or os.environ.get("ITERM_SESSION_ID"):
        candidates.insert(0, ITermBackend())

    candidates.extend([TmuxBackend(), ZellijBackend()])

    for c in candidates:
        if await c.is_available():
            return c

    raise RuntimeError(
        "No terminal multiplexer found. Please install one of: tmux, iTerm2, zellij.\n"
        "  brew install tmux      # macOS\n"
        "  apt install tmux       # Ubuntu/Debian\n"
        "  cargo install zellij   # any platform"
    )


def _make(bt: BackendType) -> PaneBackend:
    return {
        BackendType.TMUX: TmuxBackend,
        BackendType.ITERM2: ITermBackend,
        BackendType.ZELLIJ: ZellijBackend,
    }[bt]()
