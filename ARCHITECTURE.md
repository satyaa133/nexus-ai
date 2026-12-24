# Architecture

## Scope

This document describes the implemented Phase 1 screen-perception system. Voice, Gemini inference, computer control, and dashboard services are future phases and are not represented as implemented.

## Components

1. `ScreenCapture`: captures the selected MSS monitor in a worker thread and converts BGRA to contiguous RGB.
2. `ChangeDetector`: downsamples the image, converts it to grayscale, computes absolute pixel differences, and decides whether a frame is materially different.
3. `LatestFrameBuffer`: stores at most one unread frame. A new frame replaces an older unread frame.
4. `PerceptionPipeline`: orchestrates capture, detection, publication, counters, and shutdown.
5. `cli`: runs the pipeline and renders live terminal metrics.

## Concurrency model

The main pipeline is asynchronous. MSS capture and OpenCV comparison are executed using `asyncio.to_thread`, keeping blocking native operations off the event loop. Capture does not enqueue every frame. The latest-frame buffer is intentionally bounded to one frame to apply back pressure by replacement rather than queue growth.

## Data flow

```text
MSS capture -> RGB conversion -> downscale/grayscale -> frame difference
                                                       |
                                          changed? ----+---- no -> discard
                                            |
                                            yes
                                            v
                               one-slot latest-frame buffer
                                            |
                                  future inference consumer
```

## Cross-platform design

MSS supplies a common screen-capture interface for macOS, Windows, and Linux. Desktop permissions and compositor support remain platform-specific. macOS requires Screen Recording permission; Linux Wayland support varies by compositor and portal configuration.

## Performance considerations

- Requested capture cadence is configurable and is not a guaranteed FPS.
- Comparison occurs on a downscaled grayscale image.
- Unchanged frames are not published.
- The buffer cannot grow beyond one pending frame.
- Capture and comparison do not execute directly on the event loop.

## Future extension points

- Add a microphone worker that updates a versioned intent state.
- Add a Gemini inference worker that consumes the latest frame and current intent.
- Use typed, timestamped action proposals with frame and intent versions.
- Reject actions when their frame or intent version is stale.
- Add a separately permissioned execution adapter and emergency stop.
