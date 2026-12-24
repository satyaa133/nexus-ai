from __future__ import annotations

import asyncio

import numpy as np


class MicrophoneStream:
    """Callback-driven microphone stream; sounddevice is an optional dependency."""

    def __init__(self, sample_rate: int = 16000, chunk_ms: int = 100, queue_size: int = 40):
        self.sample_rate = sample_rate
        self.blocksize = max(1, int(sample_rate * chunk_ms / 1000))
        self.queue: asyncio.Queue[np.ndarray] = asyncio.Queue(maxsize=queue_size)
        self._loop = None
        self._stream = None
        self.dropped_chunks = 0

    async def start(self):
        try:
            import sounddevice as sd
        except ImportError as exc:
            raise RuntimeError(
                "Microphone support missing. Install with: pip install -e '.[voice]'"
            ) from exc
        self._loop = asyncio.get_running_loop()

        def callback(indata, frames, time_info, status):
            data = np.asarray(indata[:, 0], dtype=np.float32).copy()

            def put():
                if self.queue.full():
                    try:
                        self.queue.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                    self.dropped_chunks += 1
                self.queue.put_nowait(data)

            self._loop.call_soon_threadsafe(put)

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=self.blocksize,
            callback=callback,
        )
        self._stream.start()

    async def read(self) -> np.ndarray:
        return await self.queue.get()

    async def stop(self):
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
