from __future__ import annotations

import argparse
import asyncio
import logging

import uvicorn

from .agent.runtime import AgentRuntime
from .config import Settings
from .perception.frame_buffer import LatestFrameBuffer
from .perception.pipeline import ScreenPipeline
from .server.app import DashboardServer
from .voice.pipeline import VoicePipeline

logger = logging.getLogger(__name__)


async def serve(settings: Settings):
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    frames = LatestFrameBuffer()
    screen = ScreenPipeline(settings, frames)
    events: asyncio.Queue = asyncio.Queue(maxsize=100)
    runtime = AgentRuntime(settings, frames, events)
    voice = VoicePipeline(settings, runtime) if settings.gemini_api_key else None
    dashboard = DashboardServer(settings, screen, runtime, voice)
    config = uvicorn.Config(
        dashboard.app, host=settings.host, port=settings.port, log_level=settings.log_level.lower()
    )
    server = uvicorn.Server(config)
    tasks = [
        asyncio.create_task(screen.run(), name="observe"),
        asyncio.create_task(runtime.run(), name="infer"),
        asyncio.create_task(server.serve(), name="dashboard"),
    ]
    if voice:
        tasks.append(asyncio.create_task(voice.run(), name="listen"))
    else:
        logger.warning(
            "GEMINI_API_KEY not configured: dashboard and screen capture will run; voice/inference unavailable"
        )
    logger.info("NEXUS dashboard: http://%s:%s", settings.host, settings.port)
    try:
        await asyncio.gather(*tasks)
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        screen.stop()
        runtime.stop()
        if voice:
            await voice.stop()
        server.should_exit = True
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def main():
    parser = argparse.ArgumentParser(description="NEXUS AI voice-and-vision desktop agent")
    parser.add_argument("--host", help="Bind host (default from .env)")
    parser.add_argument("--port", type=int, help="Bind port (default from .env)")
    parser.add_argument("--dry-run", action="store_true", help="Disable desktop actions")
    args = parser.parse_args()
    settings = Settings.from_env()
    if args.host:
        settings = __import__("dataclasses").replace(settings, host=args.host)
    if args.port:
        settings = __import__("dataclasses").replace(settings, port=args.port)
    if args.dry_run:
        settings = __import__("dataclasses").replace(settings, execute_actions=False)
    try:
        asyncio.run(serve(settings))
    except KeyboardInterrupt:
        print("\\nNEXUS stopped.")


if __name__ == "__main__":
    main()
