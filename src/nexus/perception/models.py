import time
from dataclasses import dataclass

import numpy as np


@dataclass(slots=True)
class ScreenFrame:
    image: np.ndarray
    captured_at: float
    sequence: int
    change_score: float = 0.0

    @property
    def age_ms(self) -> float:
        return max(0.0, (time.perf_counter() - self.captured_at) * 1000)
