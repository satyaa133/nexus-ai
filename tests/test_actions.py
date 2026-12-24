import pytest

from nexus.agent.actions import parse_plan


def test_parse_click_plan():
    p = parse_plan({"summary": "click button", "actions": [{"type": "click", "x": 20, "y": 30}]})
    assert p.actions[0].x == 20


def test_rejects_bad_coordinates():
    with pytest.raises(ValueError):
        parse_plan({"actions": [{"type": "click", "x": -1, "y": 2}]})


def test_rejects_unsafe_key():
    with pytest.raises(ValueError):
        parse_plan({"actions": [{"type": "press_key", "key": "f12"}]})


def test_rejects_too_many_actions():
    with pytest.raises(ValueError):
        parse_plan({"actions": [{"type": "noop"}] * 6}, max_actions=5)


def test_rejects_long_text():
    with pytest.raises(ValueError):
        parse_plan({"actions": [{"type": "type_text", "text": "x" * 2001}]})
