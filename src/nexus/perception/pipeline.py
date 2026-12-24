from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass

from .change_detector import ChangeDetector
from .frame_buffer import LatestFrameBuffer
from .models import ScreenFrame
from .screen_capture import ScreenCapture


@dataclass
class PerceptionMetrics:
    captured: int = 0
    changed: int = 0
    published: int = 0
    capture_ms: float = 0.0
    fps: float = 0.0
    last_change_score: float = 0.0


class ScreenPipeline:
    def __init__(self, settings, buffer: LatestFrameBuffer):
        self.settings, self.buffer = settings, buffer
        self.detector = ChangeDetector(
            settings.change_threshold, settings.min_change_ratio, settings.downscale_width
        )
        self.metrics = PerceptionMetrics()
        self.running = False
        self._seq = 0

    async def run(self):
        self.running = True
        interval = 1.0 / self.settings.capture_fps
        start = time.perf_counter()
        with ScreenCapture(self.settings.monitor_index) as capture:
            while self.running:
                tick = time.perf_counter()
                frame, captured_at = await asyncio.to_thread(capture.grab)
                self.metrics.capture_ms = (time.perf_counter() - tick) * 1000
                self.metrics.captured += 1
                self._seq += 1
                changed, score = self.detector.changed(frame)
                self.metrics.last_change_score = score
                if changed:
                    self.metrics.changed += 1
                    self.buffer.publish(ScreenFrame(frame, captured_at, self._seq, score))
                    self.metrics.published += 1
                elapsed = time.perf_counter() - tick
                self.metrics.fps = self.metrics.captured / max(0.001, time.perf_counter() - start)
                await asyncio.sleep(max(0.0, interval - elapsed))

    def stop(self):
        self.running = False
