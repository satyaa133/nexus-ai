"""Typed data structures shared by the perception pipeline."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

Image = NDArray[np.uint8]


@dataclass(frozen=True, slots=True)
class ScreenFrame:
    sequence: int
    captured_at: float
    width: int
    height: int
    image_rgb: Image
    change_score: float = 0.0


@dataclass(frozen=True, slots=True)
class PerceptionStats:
    captured: int
    changed: int
    published: int
    replaced: int
    capture_fps: float
    last_capture_ms: float
    last_change_score: float
