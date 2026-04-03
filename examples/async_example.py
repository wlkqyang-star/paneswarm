"""Async example — for use in async applications."""

import asyncio
from paneswarm import Swarm

async def main():
    async with Swarm(backend="tmux", default_timeout=30) as s:
        s.add("api",    "cd backend && python manage.py runserver", timeout=10)
        s.add("worker", "cd backend && celery -A app worker", timeout=10)
        s.add("front",  "cd frontend && npm run dev", timeout=10)

        results = await s.run()

    for r in results:
        print(f"{r.agent_name}: {r.status.value}")

asyncio.run(main())
