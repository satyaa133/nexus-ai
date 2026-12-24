import asyncio

from .models import ScreenFrame


class LatestFrameBuffer:
    """A single-slot mailbox: producers replace stale unread frames."""

    def __init__(self):
        self._frame: ScreenFrame | None = None
        self._latest: ScreenFrame | None = None
        self._event = asyncio.Event()
        self.replaced = 0

    def publish(self, frame: ScreenFrame) -> None:
        if self._frame is not None:
            self.replaced += 1
        self._frame = frame
        self._latest = frame
        self._event.set()

    async def get(self) -> ScreenFrame:
        while self._frame is None and self._latest is None:
            await self._event.wait()
        if self._frame is not None:
            frame = self._frame
            self._frame = None
            self._event.clear()
            return frame
        return self._latest

    @property
    def latest(self) -> ScreenFrame | None:
        return self._latest
