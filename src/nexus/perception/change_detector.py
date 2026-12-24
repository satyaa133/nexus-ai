import cv2
import numpy as np


class ChangeDetector:
    def __init__(self, threshold: float = 8.0, min_change_ratio: float = 0.012, width: int = 320):
        self.threshold, self.min_change_ratio, self.width = threshold, min_change_ratio, width
        self._previous: np.ndarray | None = None

    def score(self, image: np.ndarray) -> float:
        h, w = image.shape[:2]
        target_h = max(1, round(h * self.width / max(w, 1)))
        small = cv2.resize(image, (self.width, target_h), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        if self._previous is None:
            self._previous = gray
            return 1.0
        diff = cv2.absdiff(self._previous, gray)
        self._previous = gray
        changed = float(np.count_nonzero(diff > self.threshold)) / diff.size
        return changed

    def changed(self, image: np.ndarray) -> tuple[bool, float]:
        value = self.score(image)
        return value >= self.min_change_ratio, value
