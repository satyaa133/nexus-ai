"""Environment-backed configuration for NEXUS AI."""

from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(frozen=True, slots=True)
class Settings:
    capture_fps: float = 10.0
    monitor_index: int = 1
    change_threshold: float = 8.0
    min_change_ratio: float = 0.012
    downscale_width: int = 320
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        settings = cls(
            capture_fps=float(os.getenv("NEXUS_CAPTURE_FPS", "10")),
            monitor_index=int(os.getenv("NEXUS_MONITOR_INDEX", "1")),
            change_threshold=float(os.getenv("NEXUS_CHANGE_THRESHOLD", "8.0")),
            min_change_ratio=float(os.getenv("NEXUS_MIN_CHANGE_RATIO", "0.012")),
            downscale_width=int(os.getenv("NEXUS_DOWNSCALE_WIDTH", "320")),
            log_level=os.getenv("NEXUS_LOG_LEVEL", "INFO").upper(),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if not 0.1 <= self.capture_fps <= 60:
            raise ValueError("NEXUS_CAPTURE_FPS must be between 0.1 and 60")
        if self.monitor_index < 0:
            raise ValueError("NEXUS_MONITOR_INDEX cannot be negative")
        if self.change_threshold < 0:
            raise ValueError("NEXUS_CHANGE_THRESHOLD cannot be negative")
        if not 0 <= self.min_change_ratio <= 1:
            raise ValueError("NEXUS_MIN_CHANGE_RATIO must be between 0 and 1")
        if self.downscale_width < 32:
            raise ValueError("NEXUS_DOWNSCALE_WIDTH must be at least 32")
