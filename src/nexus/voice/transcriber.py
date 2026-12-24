from __future__ import annotations

import io
import wave

import numpy as np


class GeminiTranscriber:
    def __init__(self, api_key: str, model: str):
        if not api_key:
            raise ValueError("GEMINI_API_KEY is required for voice transcription")
        try:
            from google import genai
        except ImportError as exc:
            raise RuntimeError("Install Gemini support: pip install -e '.[voice]'") from exc
        self.client = genai.Client(api_key=api_key)
        self.model = model

    @staticmethod
    def wav_bytes(samples: np.ndarray, sample_rate: int) -> bytes:
        pcm = np.clip(samples * 32768, -32768, 32767).astype("<i2")
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm.tobytes())
        return buf.getvalue()

    def transcribe_sync(self, samples: np.ndarray, sample_rate: int) -> str:
        from google.genai import types

        audio = types.Part.from_bytes(
            data=self.wav_bytes(samples, sample_rate), mime_type="audio/wav"
        )
        response = self.client.models.generate_content(
            model=self.model,
            contents=["Transcribe the spoken words exactly. Return only the transcript.", audio],
        )
        return (response.text or "").strip()

    async def transcribe(self, samples: np.ndarray, sample_rate: int) -> str:
        import asyncio

        return await asyncio.to_thread(self.transcribe_sync, samples, sample_rate)
