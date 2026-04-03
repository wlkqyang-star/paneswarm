# Contributing to PaneSwarm

Thank you for your interest in contributing. PaneSwarm is a small, focused library — contributions that keep it that way are most welcome.

## What We're Looking For

**High priority:**
- Bug fixes for existing backends (tmux, iTerm2, Zellij)
- New terminal multiplexer backends (Windows Terminal, Kitty, WezTerm)
- Improved exit code detection reliability across edge cases
- Better error messages when backends are misconfigured

**Medium priority:**
- Additional examples in `examples/`
- Documentation improvements
- Test coverage for the scheduling logic in `swarm.py`

**Out of scope (for now):**
- Web dashboards or GUI components
- Non-shell agent protocols (HTTP, gRPC, etc.)
- Anything that requires a mandatory external service

## Getting Started

```bash
git clone https://github.com/your-org/paneswarm.git
cd paneswarm
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Adding a New Backend

1. Create `paneswarm/backends/your_backend.py`
2. Subclass `PaneBackend` from `paneswarm/backends/base.py`
3. Implement all abstract methods: `name`, `is_available`, `create_pane`, `send_command`, `is_alive`, `kill_pane`, `capture_output`, `wait_for_exit`, `cleanup_session`
4. Register it in `paneswarm/backends/detect.py`
5. Export it from `paneswarm/backends/__init__.py`
6. Add a usage example in `examples/`

The `TmuxBackend` in `paneswarm/backends/tmux.py` is the reference implementation. Follow its patterns for done-marker-based exit code detection.

## Code Style

- Python 3.10+ syntax, type hints on all public functions
- `async`/`await` throughout the backend layer; sync wrappers live in `sync_api.py`
- No external dependencies — the library must stay zero-dependency
- Docstrings on all public classes and methods

## Submitting a Pull Request

1. Fork the repo and create a branch: `git checkout -b feat/your-feature`
2. Make your changes
3. Run a quick sanity check: `python -c "import paneswarm; print(paneswarm.__version__)"`
4. Open a PR with a clear description of what changed and why

## Reporting Bugs

Open an issue with:
- Your OS and terminal multiplexer version (`tmux -V`, `zellij --version`)
- The Python code that triggered the bug
- The full error message or unexpected behavior

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
