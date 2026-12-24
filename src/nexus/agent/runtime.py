from __future__ import annotations

import asyncio
import time
from dataclasses import asdict

import cv2

from ..agent.actions import parse_plan
from ..agent.gemini import GeminiAgent
from ..control.executor import ActionExecutor
from ..perception.frame_buffer import LatestFrameBuffer


class AgentRuntime:
    def __init__(self, settings, frame_buffer: LatestFrameBuffer, event_bus: asyncio.Queue):
        self.settings, self.frames, self.events = settings, frame_buffer, event_bus
        self.instructions: asyncio.Queue[str] = asyncio.Queue(maxsize=5)
        self.executor = ActionExecutor(settings.execute_actions)
        self.agent = (
            GeminiAgent(
                settings.gemini_api_key, settings.gemini_model, settings.max_actions_per_turn
            )
            if settings.gemini_api_key
            else None
        )
        self.running = False
        self.metrics = {
            "inferences": 0,
            "actions": 0,
            "inference_ms": 0.0,
            "last_instruction": "",
            "last_plan": "",
            "last_status": "idle",
            "stale_screen_drops": 0,
        }
        self._intent_version = 0

    async def submit_instruction(self, text: str):
        text = text.strip()
        if not text:
            return
        self._intent_version += 1
        if self.instructions.full():
            try:
                self.instructions.get_nowait()
            except asyncio.QueueEmpty:
                pass
        self.instructions.put_nowait(text)
        await self.emit({"type": "transcript", "text": text})

    async def emit(self, event: dict):
        if self.events.full():
            try:
                self.events.get_nowait()
            except asyncio.QueueEmpty:
                pass
        self.events.put_nowait(event)

    async def run(self):
        self.running = True
        operational_errors: tuple[type[Exception], ...] = (
            cv2.error,
            OSError,
            RuntimeError,
            TypeError,
            ValueError,
        )
        if self.agent:
            try:
                from google.genai.errors import APIError
            except ImportError:
                pass
            else:
                operational_errors += (APIError,)
            try:
                import httpx
            except ImportError:
                pass
            else:
                operational_errors += (httpx.HTTPError,)
        while self.running:
            instruction = await self.instructions.get()
            if not self.agent:
                await self.emit(
                    {"type": "error", "message": "Set GEMINI_API_KEY in .env and restart NEXUS."}
                )
                continue
            frame = await self.frames.get()
            version = self._intent_version
            self.metrics["last_instruction"] = instruction
            self.metrics["last_status"] = "inferring"
            started = time.perf_counter()
            try:
                data = await self.agent.infer(frame.image, instruction)
                # Drop results if a newer instruction arrived during inference.
                if version != self._intent_version:
                    self.metrics["last_status"] = "discarded_stale_intent"
                    await self.emit({"type": "discard", "reason": "A newer instruction arrived"})
                    continue
                latest = self.frames.latest
                if (
                    latest is not None
                    and latest.sequence != frame.sequence
                    and latest.captured_at > frame.captured_at
                ):
                    self.metrics["stale_screen_drops"] += 1
                    self.metrics["last_status"] = "discarded_stale_screen"
                    await self.emit(
                        {
                            "type": "discard",
                            "reason": "Screen changed during inference; stale coordinates discarded",
                        }
                    )
                    continue
                plan = parse_plan(data, self.settings.max_actions_per_turn)
                self.metrics["inference_ms"] = (time.perf_counter() - started) * 1000
                self.metrics["inferences"] += 1
                self.metrics["last_plan"] = plan.summary
                width, height = frame.image.shape[1], frame.image.shape[0]
                results = await self.executor.execute(plan, width, height)
                self.metrics["actions"] += sum(r.status == "executed" for r in results)
                self.metrics["last_status"] = "complete"
                await self.emit(
                    {
                        "type": "plan",
                        "summary": plan.summary,
                        "actions": [asdict(a) for a in plan.actions],
                        "results": [asdict(r) for r in results],
                        "inference_ms": self.metrics["inference_ms"],
                    }
                )
            except operational_errors as exc:
                self.metrics["last_status"] = "error"
                await self.emit({"type": "error", "message": str(exc)})

    def stop(self):
        self.running = False
        self.executor.emergency_stop()
