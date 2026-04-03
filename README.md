<p align="center">
  <img src="assets/banner.png" alt="PaneSwarm Banner" width="860"/>
</p>

<h1 align="center">🐝 PaneSwarm</h1>

<p align="center"><b>Run agents in visible terminal panes. See what they do. Take over when they break.</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/release-2026.04.01-brightgreen" alt="Release"/>
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License"/>
  <img src="https://img.shields.io/badge/backends-tmux%20%7C%20iTerm2%20%7C%20Zellij-orange" alt="Backends"/>
  <img src="https://img.shields.io/badge/zero-dependencies-lightgrey" alt="Zero dependencies"/>
</p>

> **"The problem with multi-agent frameworks isn't coordination — it's visibility. You can't fix what you can't see."**

---

## 🤔 Why PaneSwarm?

Every other multi-agent framework dumps all output into one stream. When something breaks, you have no idea which agent broke it, what it was doing, or how to recover.

PaneSwarm gives each agent its own **real, visible terminal pane**. You watch them work. You intervene when they stall.

| Capability | Other Frameworks | PaneSwarm |
|---|---|---|
| See agent output in real-time | ❌ Aggregated log stream | ✅ Dedicated terminal pane per agent |
| Take over a stuck agent manually | ❌ Kill and restart everything | ✅ `Ctrl+C` the pane, take over |
| Dependency-aware execution | ❌ Manual orchestration | ✅ Built-in `depends_on` graph |
| Works with any CLI tool or LLM agent | ❌ Framework-specific | ✅ Any shell command |
| Auto-detect terminal multiplexer | ❌ Manual config | ✅ Detects tmux / iTerm2 / Zellij |
| Structured results back to Python | ❌ Parse logs yourself | ✅ `AgentResult` objects |

---

## 🚀 Quick Start

### Install

```bash
pip install paneswarm
```

You need one terminal multiplexer (pick one):

```bash
brew install tmux        # macOS — recommended
apt install tmux         # Ubuntu / Debian
cargo install zellij     # Any platform
# iTerm2 on macOS works automatically — no extra install
```

### Run in 3 lines

```python
import paneswarm

results = paneswarm.run({
    "lint":  "npm run lint",
    "test":  "npm test",
    "build": "npm run build",
})
```

Three panes open side by side. Each runs its command. You see all output live. When done, you get structured results.

### CLI

```bash
# Run agents from the command line
paneswarm run lint="npm run lint" test="npm test" build="npm run build"

# From a JSON file
paneswarm run -f agents.json

# JSON output for scripting
paneswarm run lint="npm run lint" --json

# Check available backends
paneswarm detect
```

---

## 📦 Usage

### Parallel agents (no dependencies)

```python
import paneswarm

results = paneswarm.run({
    "api-review":  "claude -p 'Review src/api.py for security issues'",
    "test-writer": "claude -p 'Write unit tests for src/api.py'",
    "doc-writer":  "claude -p 'Write API docs for src/api.py'",
}, timeout=300)

for r in results:
    print(f"{r.agent_name}: {'OK' if r.ok else r.status.value} ({r.duration_seconds}s)")
```

### Pipeline with dependencies

```python
from paneswarm import SwarmSync

with SwarmSync() as s:
    s.add("install",  "pip install -r requirements.txt")
    s.add("lint",     "flake8 src/",   depends_on=["install"])
    s.add("test",     "pytest tests/", depends_on=["install"])
    s.add("build",    "python -m build", depends_on=["lint", "test"])

    results = s.run()
```

`install` runs first. When it finishes, `lint` and `test` start in parallel. When both pass, `build` starts. If `lint` fails, `build` is automatically skipped — no extra code needed.

### Dev server stack

```python
import paneswarm

# Start your entire local dev stack in one command
paneswarm.run({
    "backend":  "python manage.py runserver",
    "worker":   "celery -A app worker",
    "frontend": "npm run dev",
    "redis":    "redis-server",
})
```

Each service gets its own pane with its own scrolling log. No more mixed-up output.

### Async API

```python
import asyncio
from paneswarm import Swarm

async def main():
    async with Swarm(backend="tmux", default_timeout=60) as s:
        s.add("scraper",  "python scrape.py --region us")
        s.add("scraper2", "python scrape.py --region eu")
        s.add("scraper3", "python scrape.py --region ap")
        results = await s.run()

asyncio.run(main())
```

---

## 🏛️ Architecture

```text
Your Python script / CLI
        │
        ▼
  ┌─────────────┐
  │    Swarm    │  ← dependency graph, scheduling, result collection
  └──────┬──────┘
         │  auto-detects
         ▼
  ┌──────────────────────────────────┐
  │         Backend Registry         │
  │  tmux  │  iTerm2  │  Zellij     │
  └──────┬───────┬──────────┬───────┘
         │       │          │
         ▼       ▼          ▼
    Pane 1   Pane 2    Pane 3        ← each agent gets its own real terminal pane
    [lint]   [test]   [build]
         │       │          │
         └───────┴──────────┘
                 │
                 ▼
         AgentResult[]               ← structured results back to your code
         .ok / .exit_code / .stdout
```

Each pane is a **real terminal** — not a subprocess pipe. You can scroll, search, and `Ctrl+C` any pane independently.

---

## 🔧 API Reference

### `paneswarm.run()` — one-liner

```python
results = paneswarm.run(
    {"name": "command", ...},
    backend="auto",     # "auto" | "tmux" | "iterm2" | "zellij"
    timeout=60,         # seconds per agent, None = no timeout
    cwd="/path",        # working directory for all agents
)
```

### `SwarmSync` — with dependencies

```python
with SwarmSync(backend="auto", default_timeout=120) as s:
    s.add(
        "name",
        "command",
        cwd="/path",               # per-agent working directory
        env={"KEY": "value"},      # per-agent environment variables
        timeout=30,                # per-agent timeout override
        depends_on=["other"],      # wait for these agents first
    )
    results = s.run()
```

### `AgentResult`

```python
r.agent_name        # "lint"
r.ok                # True if status=DONE and exit_code=0
r.status            # AgentStatus.DONE | FAILED | TIMEOUT | KILLED
r.exit_code         # 0, 1, None (timeout)
r.stdout            # captured terminal output (last ~500 lines)
r.duration_seconds  # 3.21
r.pane_id           # "%5" (tmux pane id, for manual inspection)
```

### `paneswarm detect` — check your environment

```bash
$ paneswarm detect
Available backends:
  [OK] tmux
  [--] iterm2
  [--] zellij
```

---

## 🛠️ Troubleshooting

**`No terminal multiplexer found`**
Install tmux: `brew install tmux` (macOS) or `apt install tmux` (Linux).

**Panes open but close immediately**
Your command is finishing too fast. Add `sleep 5` at the end to keep it open, or check the `stdout` field in the result for error output.

**iTerm2 backend not detected**
Run `it2 session list` in your terminal. If it fails, enable the Python API in iTerm2 → Preferences → General → Magic.

**Timeout too short**
Pass `timeout=None` to disable timeouts, or increase the value: `paneswarm.run({...}, timeout=600)`.

---

## 📄 License

MIT — free for any use.
