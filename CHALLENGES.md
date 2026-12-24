# Challenges and solutions

This file is a factual engineering log template. Update it with the issues actually encountered on your machine before submitting it; do not present hypothetical issues as personal experiences.

## Implemented design decisions

### Back pressure from a faster screen stream

**Problem:** A screen can produce frames faster than a model can consume them. A FIFO queue can accumulate old screenshots and make decisions stale.

**Solution:** Use a single-slot latest-frame buffer. Publishing a new frame replaces an unread frame. The replacement counter makes this behavior observable.

### Cross-platform capture differences

**Problem:** Screen capture APIs and permissions differ across operating systems.

**Solution:** Use MSS behind a small capture adapter and document platform-specific permission and compositor limitations. The application does not assume macOS-only APIs.

### Blocking capture and image processing

**Problem:** Synchronous capture and image comparison can block the asyncio event loop.

**Solution:** Run capture and OpenCV comparison through `asyncio.to_thread`.

### Avoiding unnecessary inference work

**Problem:** Sending every screen frame to a model wastes inference capacity when the screen is unchanged.

**Solution:** Downscale frames and perform local grayscale difference detection. Only materially changed frames are published.

## Machine-specific issues encountered

Add exact error messages, OS/Python versions, root causes, and verified fixes here after testing on your machine.

- Issue 1: [fill in]
- Issue 2: [fill in]
- Issue 3: [fill in]
