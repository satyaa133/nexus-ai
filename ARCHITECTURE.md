# Architecture

## Goals

NEXUS separates screen observation, microphone listening, model inference, and desktop execution so slow model/network operations do not block capture or audio callbacks. The architecture favors freshness over processing every historical input.

## Components

- **ScreenPipeline:** captures MSS frames in a worker thread (`asyncio.to_thread`), compares downscaled grayscale frames using OpenCV, and publishes changed frames.
- **LatestFrameBuffer:** single-slot mailbox. New publications replace unread frames and increment a replacement counter. The last published frame is retained as a snapshot so a later instruction can still be grounded if the desktop is static.
- **MicrophoneStream:** `sounddevice.InputStream` callback copies mono float32 chunks into a bounded asyncio queue. When full, the oldest chunk is dropped to bound latency.
- **VoiceActivityDetector:** RMS-energy VAD groups speech until trailing silence or a maximum utterance duration.
- **GeminiTranscriber:** sends completed WAV utterances to Gemini on a worker thread. This is utterance-level transcription, not token-by-token streaming STT.
- **AgentRuntime:** receives transcript/text instructions, obtains the latest screen snapshot, invokes Gemini multimodal reasoning, validates JSON into a strict action schema, and discards inference if a newer instruction was submitted during the request.
- **ActionExecutor:** executes only allowlisted operations. Dry-run is the default. PyAutoGUI is imported lazily only when execution is enabled.
- **FastAPI/WebSocket:** exposes local instruction and emergency-stop endpoints and streams metrics/events.
- **React dashboard:** optional Vite UI that consumes the local API.

## Concurrency model

The runtime launches independent asyncio tasks named `observe`, `listen`, `infer`, and `dashboard`. Capture and model SDK calls are moved to worker threads so they do not block the event loop. The executor is called after inference and validation; desktop operations are moved to a worker thread.

The system uses bounded queues and latest-wins behavior. It does not queue every captured frame. A new instruction supersedes an older instruction's in-flight result using a monotonically increasing intent version. This is cancellation by result invalidation: the remote Gemini request may continue consuming time/quota, but its stale output is not executed.

## Data and trust boundaries

- Raw screen frames are held in process memory; the selected frame is sent to Google Gemini when an instruction is inferred.
- Audio is held in process memory until VAD segments an utterance; that audio is sent to Google Gemini for transcription.
- The Gemini response is untrusted input. JSON is parsed and validated against action names, coordinate bounds, key allowlist, text length, and action-count limits.
- The model prompt forbids destructive and high-impact operations, but prompts are not a security boundary.
- The API binds to `127.0.0.1` by default. Do not expose it to a network without adding authentication and origin controls.
- Execution is disabled by default. Enabling it grants the agent real control of the desktop; use a test account and harmless applications.

## Latency strategy

1. Downscale frames for change detection.
2. Drop unchanged frames.
3. Replace stale unread frames rather than building a FIFO backlog.
4. Bound microphone queue size and discard oldest audio chunks under overload.
5. Keep model requests off the event loop.
6. Invalidate results when a newer user intent arrives.
7. Limit action count and avoid long action sequences.

## Known limitations

- Gemini model output is consumed through the streaming generation API, but the structured JSON plan is validated only after the complete response arrives; speech transcription is utterance-level. No claim of sub-second end-to-end latency is made.
- The audio VAD is energy-based and may need threshold tuning for the microphone/environment.
- Current inference uses the most recent available screen snapshot plus one completed transcript; it does not yet maintain a rich long-term conversation history.
- Coordinates can become stale after inference. The prototype validates coordinates against the captured frame dimensions but does not re-capture and visually verify each action immediately before execution. Keep dry-run enabled unless testing carefully.
- Multi-monitor, Retina scaling, Wayland restrictions, protected windows, and accessibility permission behavior vary by OS.
- The built-in server has no authentication and should remain bound to localhost.
