from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

ActionType = Literal[
    "click", "double_click", "type_text", "press_key", "scroll", "hotkey", "wait", "noop"
]


@dataclass
class AgentAction:
    type: ActionType
    x: int | None = None
    y: int | None = None
    text: str | None = None
    key: str | None = None
    keys: list[str] = field(default_factory=list)
    amount: int = 0
    reason: str = ""


@dataclass
class ActionPlan:
    summary: str
    actions: list[AgentAction]


ALLOWED_KEYS = {
    "enter",
    "tab",
    "escape",
    "space",
    "backspace",
    "delete",
    "up",
    "down",
    "left",
    "right",
    "home",
    "end",
    "pageup",
    "pagedown",
    "ctrl",
    "alt",
    "shift",
    "command",
    "super",
}


def parse_plan(data: dict, max_actions: int = 5) -> ActionPlan:
    if not isinstance(data, dict):
        raise ValueError("Plan must be an object")
    raw = data.get("actions", [])
    if not isinstance(raw, list) or len(raw) > max_actions:
        raise ValueError("Invalid action count")
    actions = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Action must be an object")
        kind = item.get("type", "noop")
        if kind not in {
            "click",
            "double_click",
            "type_text",
            "press_key",
            "scroll",
            "hotkey",
            "wait",
            "noop",
        }:
            raise ValueError(f"Unsupported action: {kind}")
        action = AgentAction(
            type=kind,
            x=item.get("x"),
            y=item.get("y"),
            text=item.get("text"),
            key=item.get("key"),
            keys=item.get("keys", []),
            amount=int(item.get("amount", 0)),
            reason=str(item.get("reason", ""))[:300],
        )
        if kind in {"click", "double_click"} and (
            not isinstance(action.x, int)
            or not isinstance(action.y, int)
            or action.x < 0
            or action.y < 0
        ):
            raise ValueError("Click requires non-negative integer coordinates")
        if kind == "type_text" and (not isinstance(action.text, str) or len(action.text) > 2000):
            raise ValueError("type_text requires text of at most 2000 characters")
        if kind == "press_key" and action.key not in ALLOWED_KEYS:
            raise ValueError("Key not allowlisted")
        if kind == "hotkey" and (
            not action.keys or any(k not in ALLOWED_KEYS for k in action.keys)
        ):
            raise ValueError("Hotkey contains non-allowlisted keys")
        if kind == "scroll" and abs(action.amount) > 10:
            raise ValueError("Scroll amount out of range")
        actions.append(action)
    return ActionPlan(str(data.get("summary", ""))[:500], actions)
