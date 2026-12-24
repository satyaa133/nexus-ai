# Benchmarks

## Reporting policy

Do not publish invented latency numbers. The repository includes instrumentation and a small mailbox benchmark, but actual end-to-end results must be collected on the target computer with a configured Gemini API key and the intended model.

## Metrics to record

- Capture FPS and capture duration.
- Screen change detection time.
- Frame age when inference begins.
- Speech utterance duration and transcription latency.
- Gemini multimodal inference latency.
- Validation and execution latency.
- End-to-end latency: final speech sample / submitted instruction to action completion.
- P50, P95, P99, median, and sample count.
- Frames captured, published, replaced, and consumed.
- CPU, memory, OS, Python version, network conditions, Gemini model.

## Traditional vs concurrent experiment

Use the same computer, screen task, model, prompt, resolution, and instruction set. Run at least 30 trials per mode after 5 warm-up trials. Alternate mode order to reduce network/time bias.

**Traditional baseline:** capture a screenshot, wait for the model response, validate, execute, then capture the next screenshot. Do not start a new perception cycle while inference is pending.

**Concurrent mode:** screen observation and microphone listening continue while inference is running; use the latest-frame mailbox; invalidate outputs if the instruction version changes.

Measure from the same event boundary in both modes. Report model/network latency separately from local pipeline overhead. Include failed requests and timeouts rather than silently excluding them.

## Local mailbox microbenchmark

```bash
python scripts/benchmark.py
```

This only compares the freshness/replace behavior of a latest-wins mailbox under a simulated slow consumer. It is not a Gemini benchmark and must not be represented as end-to-end performance.

## Results template

| Metric | Sequential baseline | Concurrent NEXUS |
|---|---:|---:|
| P50 end-to-end latency (ms) | TBD | TBD |
| P95 end-to-end latency (ms) | TBD | TBD |
| P99 end-to-end latency (ms) | TBD | TBD |
| Mean model latency (ms) | TBD | TBD |
| Mean local overhead (ms) | TBD | TBD |
| Frames replaced | N/A | TBD |
| Successful action rate (%) | TBD | TBD |
| Trials | TBD | TBD |

## Environment template

- Date/time:
- OS/version:
- CPU/RAM:
- Python version:
- Gemini model:
- Network type/latency:
- Screen resolution / monitors:
- Capture FPS setting:
- Trial count:
- Notes / errors:
