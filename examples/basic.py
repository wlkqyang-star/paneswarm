"""Basic example — run 3 commands in parallel panes."""

import paneswarm

results = paneswarm.run({
    "hello":  "echo 'Hello from pane 1' && sleep 2",
    "world":  "echo 'Hello from pane 2' && sleep 3",
    "count":  "for i in 1 2 3 4 5; do echo $i; sleep 1; done",
})

for r in results:
    print(f"{r.agent_name}: {'OK' if r.ok else 'FAIL'} ({r.duration_seconds}s)")
