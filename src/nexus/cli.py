"""Command-line interface for NEXUS AI Phase 1."""

import argparse
import asyncio
import logging
import time

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table

from nexus.config import Settings
from nexus.perception.pipeline import PerceptionPipeline

console = Console()


def _dashboard(pipeline: PerceptionPipeline, elapsed: float) -> Panel:
    stats = pipeline.stats()
    table = Table.grid(padding=(0, 2))
    table.add_column(style="cyan", justify="right")
    table.add_column(style="white")
    table.add_row("Elapsed", f"{elapsed:.1f}s")
    table.add_row("Captured frames", str(stats.captured))
    table.add_row("Changed frames", str(stats.changed))
    table.add_row("Published frames", str(stats.published))
    table.add_row("Replaced unread frames", str(stats.replaced))
    table.add_row("Observed capture FPS", f"{stats.capture_fps:.2f}")
    table.add_row("Last capture time", f"{stats.last_capture_ms:.2f} ms")
    table.add_row("Last change score", f"{stats.last_change_score:.2f}")
    return Panel(table, title="NEXUS AI · Screen Perception", subtitle="Ctrl+C to stop")


async def _run(duration: float | None) -> int:
    settings = Settings.from_env()
    pipeline = PerceptionPipeline(settings)
    task = asyncio.create_task(pipeline.run(), name="nexus-screen-perception")
    started = time.perf_counter()
    try:
        with Live(_dashboard(pipeline, 0), console=console, refresh_per_second=4) as live:
            while task.done() is False:
                elapsed = time.perf_counter() - started
                live.update(_dashboard(pipeline, elapsed))
                if duration is not None and elapsed >= duration:
                    pipeline.stop()
                    break
                await asyncio.sleep(0.25)
    except (KeyboardInterrupt, asyncio.CancelledError):
        pipeline.stop()
    finally:
        pipeline.stop()
        try:
            await asyncio.wait_for(task, timeout=3.0)
        except asyncio.TimeoutError:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    console.print("\n[bold green]NEXUS perception stopped.[/bold green]")
    console.print(_dashboard(pipeline, time.perf_counter() - started))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="nexus", description="NEXUS AI cross-platform screen perception prototype"
    )
    parser.add_argument(
        "--duration", type=float, default=None,
        help="stop automatically after N seconds (default: run until Ctrl+C)",
    )
    parser.add_argument("--version", action="version", version="NEXUS AI 0.2.0")
    args = parser.parse_args()
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration must be greater than zero")
    logging.basicConfig(level=Settings.from_env().log_level)
    try:
        raise SystemExit(asyncio.run(_run(args.duration)))
    except (RuntimeError, OSError, ValueError) as exc:
        console.print(f"[bold red]Startup error:[/bold red] {exc}")
        console.print(
            "Check desktop permissions, monitor index, and whether the process has access "
            "to a graphical desktop."
        )
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
