from __future__ import annotations

import numpy as np


class VoiceActivityDetector:
    """Simple RMS energy VAD with trailing-silence utterance segmentation."""

    def __init__(
        self,
        sample_rate=16000,
        energy_threshold=450.0,
        silence_ms=700,
        min_speech_ms=250,
        max_utterance_s=12,
    ):
        self.sample_rate = sample_rate
        self.threshold = energy_threshold / 32768.0
        self.silence_samples = int(sample_rate * silence_ms / 1000)
        self.min_samples = int(sample_rate * min_speech_ms / 1000)
        self.max_samples = int(sample_rate * max_utterance_s)
        self.parts: list[np.ndarray] = []
        self.speech_samples = 0
        self.silent_samples = 0

    def feed(self, chunk: np.ndarray) -> np.ndarray | None:
        rms = float(np.sqrt(np.mean(np.square(chunk)))) if chunk.size else 0.0
        if rms >= self.threshold:
            self.parts.append(chunk.copy())
            self.speech_samples += chunk.size
            self.silent_samples = 0
        elif self.parts:
            self.parts.append(chunk.copy())
            self.silent_samples += chunk.size
        if self.parts and (
            self.silent_samples >= self.silence_samples
            or sum(p.size for p in self.parts) >= self.max_samples
        ):
            audio = np.concatenate(self.parts)
            valid = self.speech_samples >= self.min_samples
            self.parts, self.speech_samples, self.silent_samples = [], 0, 0
            return audio if valid else None
        return None
