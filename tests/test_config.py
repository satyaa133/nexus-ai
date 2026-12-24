from nexus.config import Settings


def test_defaults_are_safe():
    s = Settings()
    assert s.execute_actions is False
    assert s.capture_fps > 0
