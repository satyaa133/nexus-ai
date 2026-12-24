"""Cross-platform desktop capture using MSS (macOS, Windows and Linux)."""

import asyncio
import time
from collections.abc import AsyncIterator

import numpy as np
from mss import mss

from nexus.perception.models import ScreenFrame


class ScreenCapture:
    def __init__(self, monitor_index: int = 1, fps: float = 10.0) -> None:
        if fps <= 0:
            raise ValueError("fps must be greater than zero")
        if monitor_index < 0:
            raise ValueError("monitor_index cannot be negative")
        self.monitor_index = monitor_index
        self.interval = 1.0 / fps
        self._sequence = 0

    def _grab_sync(self) -> tuple[np.ndarray, float]:
        started = time.perf_counter()
        # One MSS context per capture keeps the implementation simple and portable.
        with mss() as sct:
            if self.monitor_index >= len(sct.monitors):
                available = max(len(sct.monitors) - 1, 0)
                raise RuntimeError(
                    f"Monitor index {self.monitor_index} is unavailable. "
                    f"MSS reports {available} physical monitor(s); use an index from 1 to "
                    f"{available}, or 0 to capture the virtual desktop."
                )
            shot = sct.grab(sct.monitors[self.monitor_index])
            # MSS returns BGRA. Convert to contiguous RGB for downstream processing.
            image = np.asarray(shot, dtype=np.uint8)[:, :, :3][:, :, ::-1].copy()
        return image, (time.perf_counter() - started) * 1000

    async def frames(self) -> AsyncIterator[tuple[ScreenFrame, float]]:
        """Yield frames at the requested cadence without blocking asyncio."""
        next_tick = time.perf_counter()
        while True:
            image, capture_ms = await asyncio.to_thread(self._grab_sync)
            self._sequence += 1
            height, width = image.shape[:2]
            yield (
                ScreenFrame(
                    sequence=self._sequence,
                    captured_at=time.perf_counter(),
                    width=width,
                    height=height,
                    image_rgb=image,
                ),
                capture_ms,
            )
            next_tick += self.interval
            delay = next_tick - time.perf_counter()
            if delay > 0:
                await asyncio.sleep(delay)
            else:
                # Never catch up with a burst of old frames after a slow capture.
                next_tick = time.perf_counter()
