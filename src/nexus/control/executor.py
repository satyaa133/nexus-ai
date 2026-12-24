from __future__ import annotations

import asyncio
from dataclasses import dataclass

from ..agent.actions import ActionPlan, AgentAction


@dataclass
class ExecutionResult:
    status: str
    detail: str


class ActionExecutor:
    """Allowlisted desktop actions. Dry-run is the default; execution requires explicit opt-in."""

    def __init__(self, enabled: bool = False):
        self.enabled = enabled
        self.stopped = asyncio.Event()

    def emergency_stop(self):
        self.stopped.set()

    def reset_stop(self):
        self.stopped.clear()

    async def execute(
        self, plan: ActionPlan, frame_width: int, frame_height: int
    ) -> list[ExecutionResult]:
        results = []
        for action in plan.actions:
            if self.stopped.is_set():
                results.append(ExecutionResult("blocked", "Emergency stop is active"))
                break
            if not self.enabled:
                results.append(
                    ExecutionResult("dry_run", f"Would execute {action.type}: {action.reason}")
                )
                continue
            try:
                await asyncio.to_thread(self._execute_one, action, frame_width, frame_height)
                results.append(ExecutionResult("executed", action.type))
            except (OSError, RuntimeError, ValueError) as exc:
                results.append(ExecutionResult("error", str(exc)))
                break
        return results

    @staticmethod
    def _execute_one(action: AgentAction, width: int, height: int):
        try:
            import pyautogui
        except ImportError as exc:
            raise RuntimeError("Install desktop control: pip install -e '.[control]'") from exc
        try:
            pyautogui.FAILSAFE = True
            sw, sh = pyautogui.size()
            if action.type in {"click", "double_click"}:
                if action.x >= width or action.y >= height:
                    raise ValueError("Coordinates outside captured screen")
                x, y = round(action.x * sw / width), round(action.y * sh / height)
                (pyautogui.click if action.type == "click" else pyautogui.doubleClick)(x, y)
            elif action.type == "type_text":
                pyautogui.write(action.text, interval=0.01)
            elif action.type == "press_key":
                pyautogui.press(action.key)
            elif action.type == "hotkey":
                pyautogui.hotkey(*action.keys)
            elif action.type == "scroll":
                pyautogui.scroll(action.amount)
            elif action.type == "wait" or action.type == "noop":
                return
        except pyautogui.PyAutoGUIException as exc:
            raise RuntimeError(str(exc)) from exc
