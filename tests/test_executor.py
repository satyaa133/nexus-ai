import pytest

from nexus.agent.actions import parse_plan
from nexus.control.executor import ActionExecutor


@pytest.mark.asyncio
async def test_executor_defaults_to_dry_run():
    ex = ActionExecutor(enabled=False)
    plan = parse_plan({"actions": [{"type": "click", "x": 1, "y": 2}]})
    result = await ex.execute(plan, 100, 100)
    assert result[0].status == "dry_run"


@pytest.mark.asyncio
async def test_emergency_stop_blocks():
    ex = ActionExecutor(enabled=True)
    ex.emergency_stop()
    plan = parse_plan({"actions": [{"type": "noop"}]})
    result = await ex.execute(plan, 100, 100)
    assert result[0].status == "blocked"
