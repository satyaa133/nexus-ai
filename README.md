# NEXUS AI

A cross-platform desktop-agent prototype for voice or text instructions grounded in screen captures.

## Overview

NEXUS observes desktop changes, optionally segments microphone input into utterances, and uses Google Gemini to transcribe speech and produce structured action plans from an instruction and screen image. Plans are validated before they reach the action executor. Execution is disabled by default.

## Key features

- MSS screen capture with OpenCV change detection.
- A latest-frame buffer that replaces unread frames instead of accumulating a screenshot backlog.
- Optional microphone input with energy-based voice activity detection and utterance-level Gemini transcription.
- Gemini image-and-instruction inference with validated, bounded action plans.
- Stale-result checks for newer instructions and newer screen frames.
- A FastAPI dashboard with instruction input, live metrics/events, and an emergency stop.
- Optional React/Vite dashboard, automated tests, and a local mailbox microbenchmark.

## Architecture overview

The asynchronous screen pipeline captures at a configurable rate and publishes frames when the change detector reports a change. A one-slot buffer favors the newest frame. The voice pipeline places microphone chunks in a bounded queue, segments speech, and sends completed utterances for transcription.

When an instruction arrives, the agent uses the latest available screen frame and sends it with the instruction to Gemini. Capture, microphone input, and model calls are kept off the event loop where they may block. The runtime discards an inference result if a newer instruction arrived or the screen changed during inference. It validates the returned plan before passing it to the executor.

The FastAPI server provides the built-in dashboard and streams metrics and events over WebSocket. See [ARCHITECTURE.md](./ARCHITECTURE.md) for implementation details.

## Technology stack

| Area | Technologies |
|---|---|
| Runtime and concurrency | Python 3.11+, `asyncio` |
| Screen perception | MSS, OpenCV, NumPy |
| Voice input | `sounddevice`, energy-based VAD |
| Transcription and planning | Google Gemini via `google-genai` |
| API and built-in dashboard | FastAPI, Uvicorn, WebSocket |
| Optional web dashboard | React, Vite |
| Optional desktop control | PyAutoGUI |
| Tests and lint | pytest, Ruff |

## Project structure

```text
src/nexus/
  perception/   screen capture, change detection, frame buffer
  voice/        microphone input, VAD, transcription
  agent/        Gemini inference, action schema, runtime
  control/      allowlisted desktop action executor
  server/       FastAPI and WebSocket dashboard
  cli.py        application entry point
  config.py     environment-based settings
dashboard/      optional React/Vite dashboard
tests/          unit tests
scripts/        local benchmark scripts
ARCHITECTURE.md architecture and data-flow notes
BENCHMARKS.md   measurement methodology
CHALLENGES.md   known engineering challenges
```

## Prerequisites

- Python 3.11 or newer.
- A macOS, Windows, or Linux desktop session. Capture and input permissions vary by OS; Wayland compositors may restrict capture or input.
- A Google Gemini API key for transcription and model inference.
- A microphone for voice input.
- Node.js 20.19+ on the 20.x line, or 22.12+, only if you want to run the optional React dashboard (versions required by the locked Vite toolchain).
- **macOS:** grant Screen Recording and Microphone permissions to the app or terminal running NEXUS; grant Accessibility permission for actual desktop actions.
- **Windows:** allow microphone access for desktop apps and run NEXUS in an interactive desktop session for capture and input.
- **Linux:** run in a graphical desktop session; `sounddevice` may require PortAudio system libraries. Wayland capture and input support varies by compositor.

## Installation and setup

Clone the repository:

```bash
git clone https://github.com/satyaa133/nexus-ai.git
cd nexus-ai
```

Create and activate a virtual environment, then install the application with voice, Gemini, desktop-control, and development dependencies.

**macOS and Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[all,dev]"
```

**Windows PowerShell** (with Python 3.11 or newer installed)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[all,dev]"
```

If PowerShell activation is restricted, use Command Prompt and run `.venv\Scripts\activate.bat` instead. On Linux, install your distribution's PortAudio package if microphone support cannot load it.

## Environment configuration

Create a local environment file from the example:

**macOS and Linux**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY` to a key from [Google AI Studio](https://aistudio.google.com/app/apikey). Keep the key private; `.env` is ignored by Git. The model setting defaults to `gemini-2.5-flash`. Without a key, the dashboard and screen capture can start, but voice transcription and Gemini inference are unavailable.

| Variable | Default | Purpose |
|---|---:|---|
| `GEMINI_API_KEY` | unset | Google AI Studio API key |
| `NEXUS_GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name |
| `NEXUS_CAPTURE_FPS` | `8` | Requested capture rate, clamped to 1-30 FPS |
| `NEXUS_MONITOR_INDEX` | `1` | MSS monitor index (`0` is the virtual desktop) |
| `NEXUS_CHANGE_THRESHOLD` | `8.0` | Grayscale pixel-difference threshold |
| `NEXUS_MIN_CHANGE_RATIO` | `0.012` | Minimum changed-pixel ratio for publishing a frame |
| `NEXUS_DOWNSCALE_WIDTH` | `320` | Width used for change detection |
| `NEXUS_AUDIO_SAMPLE_RATE` | `16000` | Microphone sample rate |
| `NEXUS_AUDIO_CHUNK_MS` | `100` | Microphone chunk duration |
| `NEXUS_VOICE_SILENCE_MS` | `700` | Trailing silence used to close an utterance |
| `NEXUS_VOICE_ENERGY_THRESHOLD` | `450` | Energy threshold used by voice activity detection |
| `NEXUS_HOST` | `127.0.0.1` | API bind address |
| `NEXUS_PORT` | `8765` | API and built-in dashboard port |
| `NEXUS_EXECUTE_ACTIONS` | `false` | Enable operating-system actions only when set to `true` |
| `NEXUS_MAX_ACTIONS_PER_TURN` | `5` | Maximum accepted actions per model response |
| `NEXUS_LOG_LEVEL` | `INFO` | Logging level |

## Running the application

With the virtual environment active and `.env` configured, start the backend:

```bash
nexus
```

Alternatively, run `python -m nexus.cli`. Both start screen capture, the agent runtime, and the FastAPI server. The server logs its address; with the default settings, open <http://127.0.0.1:8765>. Use `nexus --dry-run` to explicitly keep desktop actions disabled for that run.

## Dashboard

The backend serves a built-in dashboard at <http://127.0.0.1:8765/>. It accepts text instructions, displays activity and metrics, and provides an emergency-stop button.

The separate React/Vite dashboard is optional. Keep the backend running with its default host and port, then in another terminal run:

```bash
cd dashboard
npm ci
npm run dev
```

Open <http://127.0.0.1:5173>. This frontend connects to the backend at `127.0.0.1:8765`.

## Testing

Run from the repository root with the development dependencies installed:

```bash
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q src tests
```

## Benchmarking

Run the local mailbox benchmark:

```bash
python scripts/benchmark.py
```

It measures latest-frame queue age and replacement behavior under a simulated slow consumer; it does not measure Gemini or end-to-end latency. See [BENCHMARKS.md](./BENCHMARKS.md) for measurement methodology. No end-to-end performance figures are claimed here.

## Safety and limitations

- `NEXUS_EXECUTE_ACTIONS` defaults to `false`. To opt in, set it to `true` in `.env`, restart NEXUS, and ensure the optional PyAutoGUI dependency and required OS permissions are available. Start with harmless tasks and review plans; `nexus --dry-run` explicitly disables execution.
- Action types, key names, action count, text length, and coordinates are validated. PyAutoGUI's fail-safe remains enabled. These checks and the model prompt are safeguards, not a security boundary; NEXUS does not visually verify each action after it runs.
- NEXUS keeps frames and audio in process memory locally. It sends the selected screen image to Gemini for inference and completed audio utterances to Gemini for transcription.
- The API has no authentication and binds to localhost by default. Do not expose it to a network without adding appropriate access controls.
- Speech recognition is utterance-based, not streaming. Model/network latency is variable; inference is not guaranteed to finish within a fixed time.
- Multi-monitor behavior, display scaling, protected windows, and Linux Wayland capture/input support vary by system. See [CHALLENGES.md](./CHALLENGES.md) for known issues.

## Documentation

- [Architecture](./ARCHITECTURE.md)
- [Benchmark methodology](./BENCHMARKS.md)
- [Engineering challenges](./CHALLENGES.md)

## License

NEXUS AI is distributed under the MIT License; see [LICENSE](./LICENSE).
