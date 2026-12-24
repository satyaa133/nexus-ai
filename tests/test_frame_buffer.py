import numpy as np
import pytest

from nexus.perception.frame_buffer import LatestFrameBuffer
from nexus.perception.models import ScreenFrame


def frame(sequence: int) -> ScreenFrame:
    return ScreenFrame(
        sequence=sequence,
        captured_at=float(sequence),
        width=2,
        height=2,
        image_rgb=np.zeros((2, 2, 3), dtype=np.uint8),
    )


@pytest.mark.asyncio
async def test_buffer_returns_latest_frame_and_counts_replacements() -> None:
    buffer = LatestFrameBuffer()
    await buffer.publish(frame(1))
    await buffer.publish(frame(2))
    result = await buffer.get()
    assert result.sequence == 2
    assert buffer.replaced == 1
    assert buffer.has_frame is False


@pytest.mark.asyncio
async def test_buffer_waits_for_frame() -> None:
    buffer = LatestFrameBuffer()
    task = __import__("asyncio").create_task(buffer.get())
    await buffer.publish(frame(7))
    result = await task
    assert result.sequence == 7
