"""Small local microbenchmark for sequential vs latest-frame mailbox overhead.
This is NOT an end-to-end Gemini benchmark; it measures queueing strategy only.
"""

import asyncio
import statistics
import time

import numpy as np

from nexus.perception.frame_buffer import LatestFrameBuffer
from nexus.perception.models import ScreenFrame


async def latest_mailbox(n=500, consumer_delay=0.02):
    box = LatestFrameBuffer()
    lat = []

    async def producer():
        for i in range(n):
            box.publish(ScreenFrame(np.zeros((1, 1, 3), dtype=np.uint8), time.perf_counter(), i))
            await asyncio.sleep(0.001)

    async def consumer():
        for _ in range(max(1, int(n * 0.001 / consumer_delay) + 1)):
            f = await box.get()
            lat.append((time.perf_counter() - f.captured_at) * 1000)
            await asyncio.sleep(consumer_delay)

    await asyncio.gather(producer(), consumer())
    return lat, box.replaced


async def main():
    lat, replaced = await latest_mailbox()
    if lat:
        print(
            f"mailbox consumed={len(lat)} replaced={replaced} p50_age_ms={statistics.median(lat):.2f} p95_age_ms={sorted(lat)[int(0.95 * (len(lat) - 1))]:.2f}"
        )
    print("Note: local mailbox microbenchmark only; use BENCHMARKS.md for end-to-end protocol.")


if __name__ == "__main__":
    asyncio.run(main())
