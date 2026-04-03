# Vision

## The Problem with Invisible Agents

The dominant model for multi-agent AI systems today is the **black box**: you submit a task, agents coordinate internally, and you receive a result. The agent's reasoning, intermediate steps, and failures are hidden behind log aggregators, callback chains, and opaque orchestration layers.

This works until it doesn't. When an agent stalls, loops, or produces a subtly wrong result, you have no recourse except to restart the entire pipeline and hope for better luck. The human is treated as a passive recipient of the system's output, not a participant in its execution.

PaneSwarm is built on a different premise: **the terminal is the interface**.

## The Terminal as a Coordination Primitive

The terminal pane is the most universal, debuggable, and interruptible unit of computation available to a developer. Every tool — from `grep` to `claude` to `python` — speaks the same language: stdin, stdout, stderr, and an exit code. Every developer already knows how to read terminal output, kill a process, and take over a stuck command.

By mapping each agent to a real terminal pane, PaneSwarm makes multi-agent execution **observable by default**. You do not need a special dashboard, a log aggregator, or a debugging mode. You open your terminal, run your swarm, and watch.

## Design Principles

**1. Visibility over abstraction.**
Every agent runs in a pane you can see, scroll, and interact with. Opacity is a bug, not a feature.

**2. Interruptibility over automation.**
Any pane can be interrupted with `Ctrl+C`. Any agent can be taken over manually. The human is always in the loop, even if they choose not to intervene.

**3. Shell commands as the universal agent interface.**
Any tool that runs in a terminal is a valid agent. There is no SDK to integrate, no protocol to implement. If it runs in a shell, it runs in PaneSwarm.

**4. Structured results without structured inputs.**
Agents produce unstructured terminal output. PaneSwarm wraps that output in structured `AgentResult` objects — capturing exit code, duration, and stdout — without requiring agents to emit JSON or conform to any schema.

**5. Dependency-aware scheduling without a workflow engine.**
The `depends_on` graph is evaluated at runtime. Failed dependencies automatically skip downstream agents. No DAG configuration files, no workflow engine, no YAML.

## Roadmap

### Near-term

- **Persistent sessions**: Keep panes alive between Python runs for iterative development workflows.
- **Live result streaming**: Yield `AgentResult` objects as agents complete, rather than waiting for all agents to finish.
- **Per-pane resource limits**: CPU and memory caps via `cgroups` to prevent runaway agents from starving the host.

### Medium-term

- **Web UI overlay**: A lightweight browser-based view of all running panes, for remote development and pair debugging.
- **Agent replay**: Record a pane's full input/output and replay it deterministically for debugging.
- **Retry policies**: Configurable retry logic with exponential backoff for transient failures.

### Long-term

- **Distributed panes**: Spawn agents on remote machines over SSH, with the same local visibility model.
- **Agent memory integration**: First-class support for agents that read from and write to a shared knowledge store between runs.
- **Native Windows support**: A PowerShell / Windows Terminal backend for cross-platform parity.

## Prior Art and Inspiration

PaneSwarm's pane-splitting architecture is directly inspired by the multi-agent coordination patterns observed in production AI coding tools, which use `tmux` and `iTerm2` as execution backends for spawning sub-agents with independent terminal identities. The key insight — that terminal panes are a better coordination primitive than message queues or shared memory — is the foundation of this project.

Other influences include:

- **GNU Screen / tmux**: The original proof that terminal multiplexing is a first-class developer workflow.
- **Foreman / Overmind**: The pattern of running multiple named processes with a single command, popularized in the Rails ecosystem.
- **LangGraph / CrewAI**: Demonstrated the demand for structured multi-agent orchestration, but chose abstraction over visibility.
