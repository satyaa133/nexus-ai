# NEXUS AI

**NEXUS AI is a cross-platform, low-latency voice-and-vision desktop-agent prototype.** It observes the desktop, listens for spoken instructions, asks Google Gemini to produce a constrained action plan, and can execute allowlisted mouse/keyboard actions. Perception, listening, inference, and execution are separated into asynchronous workers.

> **Status and honest scope:** This repository is a runnable prototype, not a guarantee of sub-second end-to-end latency. Gemini calls depend on network/model latency. The default is **dry-run**: actions are displayed but not sent to the operating system. You must explicitly enable execution after reviewing the safety notes. The Gemini API integration is online and requires your own API key.

## Features

- Cross-platform desktop capture through MSS (macOS, Windows, Linux).
- Change detection with OpenCV; unchanged frames are not sent to inference.
- Single-slot latest-frame-wins buffer to prevent stale-frame backlog.
- Optional microphone capture through `sounddevice`.
- Energy-based voice activity detection and utterance segmentation.
- Gemini speech transcription and screenshot-plus-instruction reasoning.
- Structured, validated action plans with coordinate/key/text bounds.
- Dry-run by default, emergency stop, stale-intent cancellation, bounded queues.
- FastAPI/WebSocket live dashboard and optional React/Vite dashboard.
- Unit tests and a queueing microbenchmark.

## Architecture

```text
                       ┌──────────────────────────┐
Desktop ── MSS ───────▶│ Observe worker           │──┐
                       │ change detect + latest   │  │
Microphone ─ sounddev ▶│ Listen worker + VAD      │──┤
                       └──────────────────────────┘  │
                                                     ▼
                                           ┌──────────────────┐
                                           │ Shared state /   │
                                           │ bounded queues   │
                                           └────────┬─────────┘
                                                    ▼
                                           ┌──────────────────┐
                                           │ Gemini inference │
                                           │ screenshot +     │
                                           │ current intent   │
                                           └────────┬─────────┘
                                                    ▼
                                           ┌──────────────────┐
                                           │ Validate plan    │
                                           │ freshness +      │
                                           │ safety policy    │
                                           └────────┬─────────┘
                                                    ▼
                                           ┌──────────────────┐
                                           │ Execute worker   │
                                           │ dry-run by default│
                                           └──────────────────┘
```

The screen capture worker requests a configurable capture rate, but publishes only changed frames. The buffer holds one frame; a new frame replaces an unread older frame. The inference worker takes the latest available frame when an instruction arrives. If a newer instruction arrives while Gemini is generating, the older result is discarded.

## Requirements

- Python 3.11 or newer.
- macOS, Windows 10/11, or a mainstream Linux desktop session.
- Google Gemini API key for transcription and inference.
- Microphone for voice operation.
- Optional desktop-control dependency (`pyautogui`) for real mouse/keyboard execution.
- Node.js 18+ only if you want the separate React dashboard.

## Quick start

### 1. Clone and enter the repository

```bash
git clone https://github.com/YOUR_USERNAME/nexus-ai.git
cd nexus-ai
```

### 2. Create a virtual environment

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` in a PowerShell session, or activate from Command Prompt with `.venv\Scripts\activate.bat`.

### 3. Install the complete Python project

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[all,dev]"
```

The `all` extra installs voice, Gemini, and desktop-control dependencies. On Linux, `sounddevice` may require PortAudio development libraries from your distribution. If installation fails, install PortAudio and retry. On headless Linux, desktop capture/control requires a real display session; Wayland permission portals may restrict capture/control depending on the desktop environment.

### 4. Configure Gemini

Create a key at <https://aistudio.google.com/app/apikey>, then:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set:

```dotenv
GEMINI_API_KEY=PASTE_YOUR_KEY_HERE
NEXUS_GEMINI_MODEL=gemini-2.5-flash
```

Never commit `.env` or paste the key into source code. `.gitignore` excludes it.

### 5. Grant operating-system permissions

**macOS**

- Screen capture: System Settings → Privacy & Security → Screen & System Audio Recording (or Screen Recording on older macOS) → enable Terminal/VS Code.
- Microphone: System Settings → Privacy & Security → Microphone → enable the app launching NEXUS.
- Quit and reopen the terminal/IDE after changing permissions.
- For mouse/keyboard control, grant Accessibility permission to the terminal/IDE under Privacy & Security → Accessibility.

**Windows**

- Settings → Privacy & security → Microphone → allow microphone access and desktop apps.
- Screen capture generally works in the logged-in desktop session. Protected/DRM windows may be blacked out.
- Keep the process in the interactive user session for desktop control.

**Linux**

- Ensure the user session has microphone and display access.
- Install PortAudio system packages if sounddevice cannot load PortAudio.
- X11 is generally the most straightforward for desktop control. Wayland compositors may restrict global capture and input injection; behavior depends on compositor/portal configuration.

### 6. Run tests and lint

```bash
python -m pytest -q
python -m ruff check .
```

### 7. Start NEXUS

```bash
nexus
```

Or without installing the console script:

```bash
python -m nexus.cli
```

Open <http://127.0.0.1:8765>. The terminal and browser dashboard expose live metrics. Speak a short instruction, or type one into the dashboard. Example: “Open a new browser tab.”

If the microphone is unavailable, the app reports the error; use the dashboard text input for testing. Press `Ctrl+C` to stop.

## Run the React dashboard (optional)

The FastAPI server already serves a lightweight dashboard at port 8765. To run the separate React/Vite UI:

```bash
cd dashboard
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. Keep the Python server running on port 8765. The React dashboard connects to the local API/WebSocket.

## Safety: dry-run and real execution

The default is:

```dotenv
NEXUS_EXECUTE_ACTIONS=false
```

In dry-run mode, NEXUS validates and displays actions but does not control the computer. To enable actual execution, change the setting to `true`, restart NEXUS, and ensure the optional `pyautogui` dependency is installed. Review the action plan and test only in a harmless environment. PyAutoGUI's corner fail-safe remains enabled; moving the pointer to the upper-left corner can abort an action. The dashboard Emergency stop endpoint blocks subsequent actions until the process is restarted (or the internal stop is reset).

NEXUS intentionally rejects unapproved key names, out-of-bounds coordinates, excessive action counts, and long text. The model prompt instructs it not to carry out destructive, financial, security-sensitive, or irreversible actions. This is a prototype safety layer, not a security boundary. Do not use it for unattended or high-impact operations.

## Configuration reference

| Variable | Default | Description |
|---|---:|---|
| `GEMINI_API_KEY` | empty | Google AI Studio key |
| `NEXUS_GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name |
| `NEXUS_CAPTURE_FPS` | `8` | Requested screen capture rate, 1–30 |
| `NEXUS_MONITOR_INDEX` | `1` | MSS monitor index; 1 is usually primary, 0 is virtual desktop |
| `NEXUS_CHANGE_THRESHOLD` | `8.0` | Grayscale pixel-difference threshold |
| `NEXUS_MIN_CHANGE_RATIO` | `0.012` | Fraction of changed comparison pixels to publish |
| `NEXUS_DOWNSCALE_WIDTH` | `320` | Comparison image width |
| `NEXUS_AUDIO_SAMPLE_RATE` | `16000` | Microphone sample rate |
| `NEXUS_AUDIO_CHUNK_MS` | `100` | Microphone chunk duration |
| `NEXUS_VOICE_SILENCE_MS` | `700` | Trailing silence to close an utterance |
| `NEXUS_VOICE_ENERGY_THRESHOLD` | `450` | Approximate RMS threshold on 16-bit PCM scale |
| `NEXUS_HOST` | `127.0.0.1` | Local API bind address |
| `NEXUS_PORT` | `8765` | API/dashboard port |
| `NEXUS_EXECUTE_ACTIONS` | `false` | Explicitly enable OS actions |
| `NEXUS_MAX_ACTIONS_PER_TURN` | `5` | Maximum actions accepted per model response |

## API endpoints

- `GET /` — built-in dashboard.
- `GET /api/health` — health/configuration status.
- `POST /api/instruction` — `{"text":"..."}` to submit text instruction.
- `POST /api/stop` — activate emergency stop.
- `POST /api/resume` — reset emergency stop (only use after verifying state).
- `WS /ws` — metrics and event stream.

## Benchmarking

Run the local mailbox microbenchmark:

```bash
python scripts/benchmark.py
```

This measures queueing age and replacement behavior only. It does **not** measure Gemini end-to-end latency. For challenge submission, follow `BENCHMARKS.md` and report actual P50/P95/P99 results, model/network latency, hardware, operating system, and test scenario. Do not claim a sub-second target unless repeated real measurements support it.

## Troubleshooting

- **Blank screen / permission error:** grant screen capture permission and restart the launching app; check `NEXUS_MONITOR_INDEX`.
- **No microphone:** check OS microphone permissions and input device; install PortAudio if required on Linux.
- **Gemini authentication error:** verify the API key, model availability, billing/quota, and network connectivity.
- **No transcript:** lower `NEXUS_VOICE_ENERGY_THRESHOLD` carefully, check microphone input level, or increase `NEXUS_VOICE_SILENCE_MS`.
- **Actions only appear as dry-run:** this is expected. Set `NEXUS_EXECUTE_ACTIONS=true` only after safety review.
- **Wayland input/capture limitations:** use an X11 session or the compositor-supported portal path; do not assume identical behavior across Linux desktops.

## Repository layout

```text
nexus-ai/
├── src/nexus/
│   ├── perception/       # cross-platform capture, change detection, frame mailbox
│   ├── voice/            # microphone, VAD, Gemini transcription
│   ├── agent/            # Gemini vision reasoning, action schema, runtime
│   ├── control/          # validated desktop action executor
│   ├── server/           # FastAPI + WebSocket dashboard API
│   ├── config.py
│   └── cli.py
├── dashboard/            # optional React + Vite dashboard
├── tests/                # unit tests; no API key or real desktop needed
├── scripts/benchmark.py
├── ARCHITECTURE.md
├── BENCHMARKS.md
└── CHALLENGES.md
```

## License

MIT. Review third-party dependency licenses before redistribution.
