from __future__ import annotations

import time

import mss
import numpy as np


class ScreenCapture:
    """Cross-platform capture via MSS. Monitor 0 is the virtual desktop; 1 is primary."""

    def __init__(self, monitor_index: int = 1):
        self.monitor_index = monitor_index
        self._sct = None

    def __enter__(self):
        self._sct = mss.mss()
        if self.monitor_index >= len(self._sct.monitors):
            raise ValueError(
                f"Monitor index {self.monitor_index} unavailable; found {len(self._sct.monitors) - 1} display(s)"
            )
        return self

    def __exit__(self, *_):
        if self._sct:
            self._sct.close()
            self._sct = None

    def grab(self) -> tuple[np.ndarray, float]:
        if self._sct is None:
            raise RuntimeError("ScreenCapture must be used as a context manager")
        shot = self._sct.grab(self._sct.monitors[self.monitor_index])
        # MSS returns BGRA; OpenCV uses BGR.
        frame = np.asarray(shot, dtype=np.uint8)[:, :, :3].copy()
        return frame, time.perf_counter()
