# NEXUS AI

**Cross-platform, low-latency screen-perception foundation for a voice-and-vision computer-use agent.**

NEXUS is being developed for the Scogo AI engineering challenge. This repository currently contains a runnable **Phase 1: screen perception prototype**. It captures the desktop, detects visual changes, and publishes only the newest useful frame through a bounded single-slot buffer.

> Scope honesty: Phase 1 does not yet listen to the microphone, call Gemini, click/type, or claim sub-second end-to-end agent latency. Those capabilities are later phases. The current code is designed to run on macOS, Windows, and Linux where a graphical desktop session is available.

## Features in this phase

- Cross-platform desktop capture through MSS.
- RGB frame normalization for consistent downstream processing.
- Lightweight OpenCV change detection on downscaled frames.
- Asynchronous capture and image processing so the event loop is not blocked.
- Latest-frame-wins buffer: unread old frames are replaced instead of accumulating in a queue.
- Live terminal metrics: captured frames, changed frames, replacements, observed capture FPS, capture time, and change score.
- Unit tests that do not require access to a real screen.

## Architecture

```text
Desktop / monitor
      |
      v
MSS screen capture (async worker via asyncio.to_thread)
      |
      v
RGB frame normalization
      |
      v
OpenCV downscale + grayscale + frame difference
      |
      +---- unchanged frame --> discard locally
      |
      v
LatestFrameBuffer (one slot; newest frame replaces unread frame)
      |
      v
Future inference worker (Phase 3)
```

### Why a latest-frame buffer?

A screen can produce frames faster than a remote model can process them. An unbounded FIFO queue would make inference increasingly stale. The single-slot buffer intentionally drops obsolete frames and keeps the most recent frame available. `replaced` counts frames overwritten before a consumer retrieved them.

## Supported platforms

| Platform | Status | Notes |
|---|---|---|
| macOS 13+ | Supported | Grant Screen Recording permission to the terminal or IDE. |
| Windows 10/11 | Supported | Run inside the logged-in desktop session. |
| Linux desktop | Supported | Requires an active graphical session; X11 is generally the simplest setup. Wayland capture permissions/compositor support vary. |

Python 3.11 or newer is required. Python 3.12 is a good default. Use the same steps below on all operating systems, changing only virtual-environment activation.

## Quick setup

### 1. Install prerequisites

- Install Python 3.11+ from [python.org](https://www.python.org/downloads/) or your OS package manager.
- Install Git.
- Make sure you are logged into a desktop session (not a headless server/SSH-only session).

Check versions:

```bash
python --version
git --version
```

On some macOS/Linux systems, use `python3` instead of `python` in the commands below.

### 2. Clone the repository

Replace the placeholder with your actual public GitHub URL after creating the repository:

```bash
git clone https://github.com/YOUR_USERNAME/nexus-ai.git
cd nexus-ai
```

If you are testing the downloaded ZIP, extract it and open a terminal in the extracted `nexus-ai` directory instead.

### 3. Create and activate a virtual environment

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell:**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

### 4. Install NEXUS and development tools

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

This installs the application, screen capture, OpenCV, NumPy, configuration loader, terminal UI, pytest, and Ruff.

### 5. Create local configuration

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

The defaults are safe for a first run. `.env` is ignored by Git and should not be committed.

### 6. Grant screen-capture permission

**macOS:** Open **System Settings → Privacy & Security → Screen & System Audio Recording** (wording can vary by macOS release). Enable the terminal application or IDE that launches NEXUS. Quit and reopen that application after changing permission. On newer macOS releases, Screen Recording may be listed as **Screen & System Audio Recording**.

**Windows:** Allow desktop capture if prompted by security software. Run NEXUS in the interactive logged-in desktop session.

**Linux:** Use a graphical session. On Wayland, desktop capture may be restricted by the compositor and may require an approved portal or XWayland environment. If MSS cannot capture, test from an X11 session or consult your desktop environment's capture permissions.

### 7. Run NEXUS

Run continuously until Ctrl+C:

```bash
nexus
```

Run for 30 seconds:

```bash
nexus --duration 30
```

Show version:

```bash
nexus --version
```

You should see a terminal dashboard updating approximately four times per second. Move windows, scroll, or change content to observe the changed-frame counters. The first captured frame is always published as the baseline.

## Configuration

Edit `.env` to tune capture and change detection:

| Variable | Default | Description |
|---|---:|---|
| `NEXUS_CAPTURE_FPS` | `10` | Requested capture cadence; actual FPS depends on OS and hardware. |
| `NEXUS_MONITOR_INDEX` | `1` | MSS monitor index. `0` captures the virtual desktop; `1` is usually the first physical monitor. |
| `NEXUS_CHANGE_THRESHOLD` | `8.0` | Mean pixel-difference threshold. |
| `NEXUS_MIN_CHANGE_RATIO` | `0.012` | Minimum fraction of comparison pixels that must exceed the threshold. |
| `NEXUS_DOWNSCALE_WIDTH` | `320` | Width used for inexpensive comparison. |
| `NEXUS_LOG_LEVEL` | `INFO` | Python logging level. |

If monitor index 1 is unavailable, set `NEXUS_MONITOR_INDEX=0` to capture the virtual desktop. Monitor numbering is provided by MSS and can differ by system.

## Run tests and lint

Tests use synthetic images and do not need screen-recording permissions:

```bash
python -m pytest -q
python -m ruff check .
```

Optional: run the tests from a clean environment to confirm installation works:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

## Gemini API (later phase)

The initial screen-perception phase does not call Gemini and does not require an API key. When Gemini inference is added, install the optional SDK with:

```bash
python -m pip install -e ".[gemini]"
```

Set `GEMINI_API_KEY` in `.env` only when the Gemini integration is implemented. Create/manage keys through [Google AI Studio](https://aistudio.google.com/app/apikey). Never commit `.env`, API keys, screenshots, or personal data.

## Troubleshooting

**`nexus: command not found`**

Activate `.venv` again and reinstall with `python -m pip install -e ".[dev]"`. You can also run `python -m nexus.cli` only if a module entry point is added; the supported command is `nexus` after installation.

**Permission denied / black screen on macOS**

Grant Screen Recording permission to the exact terminal/IDE process, fully quit and reopen it, then run again.

**Monitor index unavailable**

Set `NEXUS_MONITOR_INDEX=0` in `.env`. MSS uses index 0 for the virtual desktop and positive indexes for physical monitors.

**Linux Wayland capture fails**

This depends on compositor and portal support. Try an X11 session or a desktop environment that permits MSS capture. This is an OS-level limitation, not a NEXUS inference issue.

**Capture FPS is lower than configured**

The setting is a requested cadence, not a guarantee. Screen resolution, desktop compositor, OS permissions, CPU load, and capture backend affect actual throughput.

## Privacy and safety

- Phase 1 processes screen frames locally; it does not transmit screenshots to a cloud service.
- Avoid displaying passwords, payment details, private messages, or confidential information while testing.
- No mouse or keyboard actions are executed in this phase.
- Future computer-control features must require explicit user consent, validate actions, and provide an emergency stop.

## Current project status

| Phase | Scope | Status |
|---|---|---|
| 1 | Cross-platform screen capture, change detection, latest-frame buffer, metrics | Implemented |
| 2 | Microphone capture and speech recognition | Planned |
| 3 | Gemini multimodal inference and structured action planning | Planned |
| 4 | Safe mouse/keyboard execution, cancellation, stale-action checks | Planned |
| 5 | React monitoring dashboard | Planned |
| 6 | Sequential-vs-concurrent benchmark harness | Planned |
| 7 | Demo, final documentation and submission package | Planned |

## Repository layout

```text
nexus-ai/
├── src/nexus/
│   ├── config.py
│   ├── cli.py
│   └── perception/
│       ├── change_detector.py
│       ├── frame_buffer.py
│       ├── models.py
│       ├── pipeline.py
│       └── screen_capture.py
├── tests/
│   ├── test_change_detector.py
│   ├── test_config.py
│   └── test_frame_buffer.py
├── .env.example
├── .gitignore
├── ARCHITECTURE.md
├── BENCHMARKS.md
├── CHALLENGES.md
├── LICENSE
├── pyproject.toml
└── README.md
```

## License

MIT. See [LICENSE](LICENSE).
