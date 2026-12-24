import numpy as np

from nexus.perception.change_detector import ChangeDetector


def test_first_frame_is_changed():
    d = ChangeDetector()
    assert d.changed(np.zeros((100, 100, 3), dtype=np.uint8))[0]


def test_identical_frame_is_not_changed():
    d = ChangeDetector(min_change_ratio=0.01)
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    d.changed(img)
    assert not d.changed(img)[0]


def test_large_change_detected():
    d = ChangeDetector(min_change_ratio=0.01)
    a = np.zeros((100, 100, 3), dtype=np.uint8)
    b = a.copy()
    b[:, :] = 255
    d.changed(a)
    assert d.changed(b)[0]
