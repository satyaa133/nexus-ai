from __future__ import annotations

import wave

from .audio import MicrophoneStream
from .transcriber import GeminiTranscriber
from .vad import VoiceActivityDetector


class VoicePipeline:
    def __init__(self, settings, runtime):
        self.settings, self.runtime = settings, runtime
        self.mic = MicrophoneStream(settings.audio_sample_rate, settings.audio_chunk_ms)
        self.vad = VoiceActivityDetector(
            settings.audio_sample_rate, settings.voice_energy_threshold, settings.voice_silence_ms
        )
        self.transcriber = GeminiTranscriber(settings.gemini_api_key, settings.gemini_model)
        self.running = False
        self.metrics = {
            "chunks": 0,
            "utterances": 0,
            "transcripts": 0,
            "errors": 0,
            "dropped_chunks": 0,
            "last_transcription_ms": 0.0,
        }

    async def run(self):
        await self.mic.start()
        self.running = True
        try:
            transcription_errors: tuple[type[Exception], ...] = (
                OSError,
                ValueError,
                wave.Error,
            )
            try:
                from google.genai.errors import APIError
            except ImportError:
                pass
            else:
                transcription_errors += (APIError,)
            try:
                import httpx
            except ImportError:
                pass
            else:
                transcription_errors += (httpx.HTTPError,)
            while self.running:
                chunk = await self.mic.read()
                self.metrics["chunks"] += 1
                utterance = self.vad.feed(chunk)
                self.metrics["dropped_chunks"] = self.mic.dropped_chunks
                if utterance is None:
                    continue
                self.metrics["utterances"] += 1
                import time

                started = time.perf_counter()
                try:
                    transcript = await self.transcriber.transcribe(
                        utterance, self.settings.audio_sample_rate
                    )
                    self.metrics["last_transcription_ms"] = (time.perf_counter() - started) * 1000
                    if transcript:
                        self.metrics["transcripts"] += 1
                        await self.runtime.submit_instruction(transcript)
                except transcription_errors as exc:
                    self.metrics["errors"] += 1
                    await self.runtime.emit({"type": "error", "message": f"Transcription: {exc}"})
        finally:
            await self.mic.stop()

    async def stop(self):
        self.running = False
        await self.mic.stop()
