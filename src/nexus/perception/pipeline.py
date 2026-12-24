"""Async screen-perception pipeline."""

import asyncio
import time

from nexus.config import Settings
from nexus.perception.change_detector import ChangeDetector
from nexus.perception.frame_buffer import LatestFrameBuffer
from nexus.perception.models import PerceptionStats, ScreenFrame
from nexus.perception.screen_capture import ScreenCapture


class PerceptionPipeline:
    def __init__(self, config: Settings) -> None:
        config.validate()
        self.config = config
        self.buffer = LatestFrameBuffer()
        self.capture = ScreenCapture(config.monitor_index, config.capture_fps)
        self.detector = ChangeDetector(
            config.change_threshold, config.min_change_ratio, config.downscale_width
        )
        self.captured = 0
        self.changed = 0
        self.published = 0
        self.last_capture_ms = 0.0
        self.last_change_score = 0.0
        self.started_at = time.perf_counter()
        self._stop = asyncio.Event()

    async def run(self) -> None:
        async for frame, capture_ms in self.capture.frames():
            if self._stop.is_set():
                break
            self.captured += 1
            self.last_capture_ms = capture_ms
            is_changed, score = await asyncio.to_thread(
                self.detector.changed, frame.image_rgb
            )
            self.last_change_score = score
            if is_changed:
                changed_frame = ScreenFrame(
                    sequence=frame.sequence,
                    captured_at=frame.captured_at,
                    width=frame.width,
                    height=frame.height,
                    image_rgb=frame.image_rgb,
                    change_score=score,
                )
                await self.buffer.publish(changed_frame)
                self.changed += 1
                self.published += 1

    def stop(self) -> None:
        self._stop.set()

    def stats(self) -> PerceptionStats:
        elapsed = max(time.perf_counter() - self.started_at, 1e-9)
        return PerceptionStats(
            captured=self.captured,
            changed=self.changed,
            published=self.published,
            replaced=self.buffer.replaced,
            capture_fps=self.captured / elapsed,
            last_capture_ms=self.last_capture_ms,
            last_change_score=self.last_change_score,
        )
