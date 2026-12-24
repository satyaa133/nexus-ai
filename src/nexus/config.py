from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    capture_fps: float = 8.0
    monitor_index: int = 1
    change_threshold: float = 8.0
    min_change_ratio: float = 0.012
    downscale_width: int = 320
    audio_sample_rate: int = 16000
    audio_chunk_ms: int = 100
    voice_silence_ms: int = 700
    voice_energy_threshold: float = 450.0
    host: str = "127.0.0.1"
    port: int = 8765
    execute_actions: bool = False
    max_actions_per_turn: int = 5
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv()

        def num(name, default, cast):
            try:
                return cast(os.getenv(name, str(default)))
            except (TypeError, ValueError):
                return default

        return cls(
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            gemini_model=os.getenv("NEXUS_GEMINI_MODEL", "gemini-2.5-flash"),
            capture_fps=max(1.0, min(30.0, num("NEXUS_CAPTURE_FPS", 8, float))),
            monitor_index=max(0, num("NEXUS_MONITOR_INDEX", 1, int)),
            change_threshold=max(0.0, num("NEXUS_CHANGE_THRESHOLD", 8, float)),
            min_change_ratio=max(0.0, min(1.0, num("NEXUS_MIN_CHANGE_RATIO", 0.012, float))),
            downscale_width=max(64, num("NEXUS_DOWNSCALE_WIDTH", 320, int)),
            audio_sample_rate=num("NEXUS_AUDIO_SAMPLE_RATE", 16000, int),
            audio_chunk_ms=num("NEXUS_AUDIO_CHUNK_MS", 100, int),
            voice_silence_ms=num("NEXUS_VOICE_SILENCE_MS", 700, int),
            voice_energy_threshold=num("NEXUS_VOICE_ENERGY_THRESHOLD", 450, float),
            host=os.getenv("NEXUS_HOST", "127.0.0.1"),
            port=num("NEXUS_PORT", 8765, int),
            execute_actions=os.getenv("NEXUS_EXECUTE_ACTIONS", "false").lower() == "true",
            max_actions_per_turn=max(1, min(10, num("NEXUS_MAX_ACTIONS_PER_TURN", 5, int))),
            log_level=os.getenv("NEXUS_LOG_LEVEL", "INFO").upper(),
        )
