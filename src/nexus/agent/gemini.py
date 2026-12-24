from __future__ import annotations

import asyncio
import json
import re

import cv2

SYSTEM_PROMPT = """You are NEXUS, a cautious desktop computer-use agent. Given a screenshot and a user's voice instruction, return a JSON object only: {\"summary\": string, \"actions\": [{\"type\": \"click|double_click|type_text|press_key|scroll|hotkey|wait|noop\", ...}]}. Coordinates are absolute pixels in the supplied screenshot. Allowed fields: click/double_click x,y; type_text text; press_key key; hotkey keys array; scroll amount integer -10..10; wait; noop. Do not perform destructive, financial, security-sensitive, or irreversible actions. For sending, purchasing, deleting, publishing, installing, or changing security settings, return noop and explain that human confirmation is required. If screen evidence is insufficient, return noop. Never invent coordinates. Keep actions to the minimum needed."""


class GeminiAgent:
    def __init__(self, api_key: str, model: str, max_actions: int = 5):
        if not api_key:
            raise ValueError("Set GEMINI_API_KEY in .env")
        try:
            from google import genai
        except ImportError as exc:
            raise RuntimeError("Install Gemini: pip install -e '.[voice]'") from exc
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.max_actions = max_actions

    def infer_sync(self, image_bgr, instruction: str) -> dict:
        from google.genai import types

        ok, encoded = cv2.imencode(".jpg", image_bgr, [cv2.IMWRITE_JPEG_QUALITY, 75])
        if not ok:
            raise RuntimeError("Could not encode screenshot")
        prompt = f"{SYSTEM_PROMPT}\nUser instruction: {instruction}\nMaximum actions: {self.max_actions}. Return valid JSON only."
        response = self.client.models.generate_content(
            model=self.model,
            contents=[
                prompt,
                types.Part.from_bytes(data=encoded.tobytes(), mime_type="image/jpeg"),
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json", temperature=0.1
            ),
        )
        raw = (response.text or "{}").strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise TypeError("Gemini response was not a JSON object")
        return data

    async def infer(self, image_bgr, instruction: str) -> dict:
        return await asyncio.to_thread(self.infer_sync, image_bgr, instruction)
