import numpy as np
import pytest

from nexus.perception.change_detector import ChangeDetector


def test_first_frame_is_changed() -> None:
    detector = ChangeDetector()
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    changed, score = detector.changed(image)
    assert changed is True
    assert score == 255.0


def test_identical_frame_is_not_changed() -> None:
    detector = ChangeDetector()
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    detector.changed(image)
    changed, score = detector.changed(image.copy())
    assert changed is False
    assert score == 0.0


def test_large_change_is_detected() -> None:
    detector = ChangeDetector(threshold=8, min_change_ratio=0.01)
    detector.changed(np.zeros((100, 200, 3), dtype=np.uint8))
    changed, score = detector.changed(np.full((100, 200, 3), 255, dtype=np.uint8))
    assert changed is True
    assert score > 200


def test_rejects_invalid_image_shape() -> None:
    detector = ChangeDetector()
    with pytest.raises(ValueError):
        detector.changed(np.zeros((100, 200), dtype=np.uint8))


def test_rejects_invalid_thresholds() -> None:
    with pytest.raises(ValueError):
        ChangeDetector(min_change_ratio=1.5)
