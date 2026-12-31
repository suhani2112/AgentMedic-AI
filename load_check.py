"""Bounded local-only ASGI load check. Does not contact upstream providers."""
import asyncio
import os
import statistics
import time
import httpx

os.environ["PUBLIC_DEMO"] = "1"
from app import app


async def check():
    durations = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://local") as client:
        async def worker():
            for _ in range(25):
                start = time.perf_counter()
                result = await client.get("/")
                result.raise_for_status()
                assert "AgentMedic" in result.text
                durations.append(1000*(time.perf_counter()-start))
        await asyncio.gather(*(worker() for _ in range(8)))
        data = dict(latency_ms=100, retries=0, error_rate=0)
        for _ in range(60):
            (await client.post("/predict",json=data)).raise_for_status()
        limited = await client.post("/predict",json=data)
        assert limited.status_code == 429 and limited.headers["Retry-After"] == "60"
    print(f"{len(durations)} dashboard reads, 8 workers, median {statistics.median(durations):.1f} ms, "
          f"p95 {sorted(durations)[189]:.1f} ms. Request 61 correctly limited.")


if __name__ == "__main__":
    asyncio.run(check())
