import asyncio

import numpy as np
import pytest

from nexus.perception.frame_buffer import LatestFrameBuffer
from nexus.perception.models import ScreenFrame


@pytest.mark.asyncio
async def test_latest_frame_wins():
    b = LatestFrameBuffer()
    for i in range(3):
        b.publish(ScreenFrame(np.zeros((2, 2, 3), dtype=np.uint8), 0, i))
    frame = await b.get()
    assert frame.sequence == 2
    assert b.replaced == 2


@pytest.mark.asyncio
async def test_get_waits_for_frame():
    b = LatestFrameBuffer()
    task = asyncio.create_task(b.get())
    await asyncio.sleep(0)
    b.publish(ScreenFrame(np.zeros((1, 1, 3), dtype=np.uint8), 0, 7))
    assert (await task).sequence == 7
