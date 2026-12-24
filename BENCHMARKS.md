# Benchmarks

## Current status

No end-to-end agent latency benchmark is claimed in Phase 1 because voice input, Gemini inference, and computer-action execution are not implemented yet.

The running CLI reports live local perception metrics:

- Captured frame count.
- Changed frame count.
- Published frame count.
- Replaced unread frame count.
- Observed capture FPS.
- Most recent screen-capture duration.
- Most recent mean pixel-difference score.

## Reproducible local procedure

1. Install the project using the README instructions.
2. Close sensitive windows and grant desktop capture permission.
3. Run `nexus --duration 60`.
4. During the run, leave the desktop idle for 15 seconds, scroll a page for 15 seconds, switch windows for 15 seconds, and leave it idle for the remaining 15 seconds.
5. Record the final dashboard values, OS version, CPU, display resolution, configured FPS, and monitor index.
6. Repeat three times and report median observed FPS and capture time.

## Comparison methodology for later phases

The traditional baseline will execute capture -> inference -> action sequentially. The concurrent version will run observe, listen, infer, and execute workers independently with latest-frame-wins back pressure. Both modes must use the same model, prompt, task set, machine, network, and model settings.

Report P50, P95, and P99 end-to-end latency, voice-to-action latency, screen-to-action latency, model time, capture time, dropped/replaced frames, action success rate, and CPU/memory use. Do not compare only average latency or mix local and network/model latency.

## Results table

Populate this table only with measurements from actual runs.

| Run | OS / hardware | Requested FPS | Observed FPS | Capture ms | Notes |
|---|---|---:|---:|---:|---|
| Not measured | — | — | — | — | Fill after running on target machines. |
