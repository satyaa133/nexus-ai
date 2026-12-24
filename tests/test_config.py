import pytest

from nexus.config import Settings


def test_default_settings_are_valid() -> None:
    Settings().validate()


@pytest.mark.parametrize("fps", [0, -1, 61])
def test_invalid_fps_is_rejected(fps: float) -> None:
    with pytest.raises(ValueError):
        Settings(capture_fps=fps).validate()
