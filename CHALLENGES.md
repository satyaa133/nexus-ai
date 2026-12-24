# Engineering challenges and solutions

This document records the design challenges addressed in the prototype. Replace or extend it with issues observed during real cross-platform testing.

## 1. Screen capture can outpace inference

**Challenge:** A FIFO screenshot queue grows stale when the desktop produces frames faster than a remote model can process them.

**Solution:** Use a one-slot latest-frame mailbox. Publishing a new frame replaces an unread frame, bounding memory and favoring current UI state. Count replacements for diagnostics.

## 2. Blocking capture and model SDK calls

**Challenge:** Synchronous screen capture, speech transcription, or model calls can stall the asyncio event loop and delay microphone/capture workers.

**Solution:** Run blocking capture and Gemini SDK calls through `asyncio.to_thread`. The microphone callback only copies data and schedules a bounded queue insertion.

## 3. Microphone overload and silence segmentation

**Challenge:** Continuous audio can accumulate when transcription takes longer than the spoken utterance interval; a fixed energy threshold may also vary by microphone.

**Solution:** Use a bounded audio queue with oldest-chunk dropping and a configurable RMS VAD with trailing-silence segmentation. Thresholds remain tunable; this is not a production-grade neural VAD.

## 4. Instructions can change during inference

**Challenge:** A user may issue a correction while Gemini is still generating an action plan for the earlier instruction.

**Solution:** Increment an intent version for each instruction. Before executing a model result, compare its captured version with the current version and discard stale results.

## 5. Model output is untrusted

**Challenge:** Model-generated JSON may be malformed, contain unsupported operations, or include invalid coordinates/keys/text.

**Solution:** Parse into a constrained action schema, enforce a maximum action count, allowlist key names, bound text length, and validate coordinate shape/range. Keep execution disabled by default.

## 6. Cross-platform permissions differ

**Challenge:** Screen and input access differ across macOS, Windows, X11, and Wayland.

**Solution:** Use MSS for capture and PyAutoGUI for optional basic control, document OS-specific permissions, and avoid claiming that every compositor exposes identical capabilities. Test on each target OS before submission.

## 7. Honest latency claims

**Challenge:** Remote inference latency is variable and cannot be guaranteed below one second by local concurrency alone.

**Solution:** Instrument local and remote stages separately and provide a repeatable baseline-vs-concurrent protocol. Do not claim a target is achieved until real measurements support it.
