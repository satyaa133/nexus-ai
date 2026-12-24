"""Low-cost image change detection."""

import cv2
import numpy as np


class ChangeDetector:
    def __init__(
        self,
        threshold: float = 8.0,
        min_change_ratio: float = 0.012,
        downscale_width: int = 320,
    ) -> None:
        if threshold < 0:
            raise ValueError("threshold cannot be negative")
        if not 0 <= min_change_ratio <= 1:
            raise ValueError("min_change_ratio must be between 0 and 1")
        if downscale_width < 32:
            raise ValueError("downscale_width must be at least 32")
        self.threshold = threshold
        self.min_change_ratio = min_change_ratio
        self.downscale_width = downscale_width
        self._previous: np.ndarray | None = None

    def _prepare(self, image_rgb: np.ndarray) -> np.ndarray:
        if image_rgb.ndim != 3 or image_rgb.shape[2] != 3:
            raise ValueError("image must have shape (height, width, 3) in RGB format")
        height, width = image_rgb.shape[:2]
        if width < 1 or height < 1:
            raise ValueError("image dimensions must be non-zero")
        target_height = max(1, round(height * self.downscale_width / width))
        resized = cv2.resize(
            image_rgb, (self.downscale_width, target_height), interpolation=cv2.INTER_AREA
        )
        return cv2.cvtColor(resized, cv2.COLOR_RGB2GRAY)

    def changed(self, image_rgb: np.ndarray) -> tuple[bool, float]:
        """Return (is_changed, mean_absolute_pixel_difference)."""
        current = self._prepare(image_rgb)
        if self._previous is None or self._previous.shape != current.shape:
            self._previous = current
            return True, 255.0
        difference = cv2.absdiff(self._previous, current)
        score = float(np.mean(difference))
        changed_ratio = float(np.count_nonzero(difference > self.threshold) / difference.size)
        self._previous = current
        return score >= self.threshold and changed_ratio >= self.min_change_ratio, score
