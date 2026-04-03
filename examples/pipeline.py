"""Pipeline example — agents with dependencies."""

from paneswarm import SwarmSync

with SwarmSync() as s:
    s.add("install",  "pip install -r requirements.txt")
    s.add("lint",     "flake8 src/", depends_on=["install"])
    s.add("test",     "pytest tests/", depends_on=["install"])
    s.add("build",    "python -m build", depends_on=["lint", "test"])

    results = s.run()

for r in results:
    print(f"{r.agent_name}: {r.status.value} (exit={r.exit_code}, {r.duration_seconds}s)")
