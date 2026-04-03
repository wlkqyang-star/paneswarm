"""LLM Agent example — run multiple AI coding agents in parallel panes.

Each agent gets its own visible terminal pane. You can watch them work
in real-time, and Ctrl+C any pane to take over manually.
"""

from paneswarm import SwarmSync

# Each "agent" is just a shell command that calls your LLM CLI tool.
# Replace with your actual agent command (e.g., aider, claude, claw, etc.)

with SwarmSync(default_timeout=300) as s:
    s.add(
        "reviewer",
        'claude -p "Review the code in src/auth.py for security issues. Write findings to /tmp/review.md"',
    )
    s.add(
        "tester",
        'claude -p "Write unit tests for src/auth.py. Save to tests/test_auth.py"',
    )
    s.add(
        "documenter",
        'claude -p "Write API documentation for src/auth.py. Save to docs/auth.md"',
        depends_on=["reviewer"],  # Wait for review before documenting
    )

    results = s.run()

print("\n=== Results ===")
for r in results:
    print(f"  {r.agent_name}: {'OK' if r.ok else r.status.value} ({r.duration_seconds}s)")
