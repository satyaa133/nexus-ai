import numpy as np

from nexus.voice.vad import VoiceActivityDetector


def test_vad_returns_utterance_after_silence():
    vad = VoiceActivityDetector(
        sample_rate=1000, energy_threshold=100, silence_ms=200, min_speech_ms=100
    )
    speech = np.ones(150, dtype=np.float32) * 0.2
    silence = np.zeros(200, dtype=np.float32)
    assert vad.feed(speech) is None
    result = vad.feed(silence)
    assert result is not None and result.size == 350


def test_vad_ignores_short_noise():
    vad = VoiceActivityDetector(
        sample_rate=1000, energy_threshold=100, silence_ms=100, min_speech_ms=200
    )
    assert vad.feed(np.ones(50, dtype=np.float32) * 0.2) is None
    assert vad.feed(np.zeros(100, dtype=np.float32)) is None
