"""A bounded, latest-frame-wins async buffer."""

import asyncio

from nexus.perception.models import ScreenFrame


class LatestFrameBuffer:
    """Single-slot buffer: publishing replaces any frame not yet consumed."""

    def __init__(self) -> None:
        self._frame: ScreenFrame | None = None
        self._ready = asyncio.Event()
        self.replaced = 0

    async def publish(self, frame: ScreenFrame) -> None:
        if self._frame is not None:
            self.replaced += 1
        self._frame = frame
        self._ready.set()

    async def get(self) -> ScreenFrame:
        await self._ready.wait()
        # No await between reading and clearing: atomic with respect to this event loop.
        frame = self._frame
        self._frame = None
        self._ready.clear()
        if frame is None:  # Defensive; should not occur on a single asyncio loop.
            return await self.get()
        return frame

    @property
    def has_frame(self) -> bool:
        return self._frame is not None
