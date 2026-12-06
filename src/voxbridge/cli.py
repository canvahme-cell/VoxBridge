"""Typer CLI for voxbridge."""

from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from voxbridge.core.pipeline import run_extraction_pipeline
from voxbridge.utils.ffmpeg import get_ffmpeg_exe

app = typer.Typer(
    name="voxbridge",
    help="Exact Voice Extraction & Visual Style Blueprint Engine for AI Video Agents.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def extract(
    source: str = typer.Argument(..., help="Public video URL (YouTube/FB) or local file path."),
    keyword: Optional[str] = typer.Option(None, "--keyword", "-k", help="Target topic/keyword for the downstream video agent."),
    out: Path = typer.Option(Path("./bundles/latest"), "--out", "-o", help="Output directory for the production bundle."),
    whisper_model: str = typer.Option("base", "--whisper-model", help="faster-whisper model size (tiny, base, small, medium)."),
    no_demucs: bool = typer.Option(False, "--no-demucs", help="Skip Demucs and use fast CPU FFmpeg vocal filter."),
    cache_dir: Optional[Path] = typer.Option(None, "--cache-dir", help="Optional custom cache directory."),
) -> None:
    """Extract exact clean voiceover, word timestamps, and visual style blueprint."""
    console.print(f"[bold cyan]voxbridge[/bold cyan] extracting from: {source}")
    manifest = run_extraction_pipeline(
        source=source,
        output_dir=out,
        keyword=keyword,
        whisper_model=whisper_model,
        prefer_demucs=not no_demucs,
        cache_dir=cache_dir,
    )

    table = Table(title="voxbridge Production Bundle Ready")
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Voiceover (Exact)", manifest.files["voiceover"])
    table.add_row("Isolation Backend", manifest.audio.isolation_backend)
    table.add_row("Duration (s)", str(manifest.audio.duration_seconds))
    table.add_row("Transcript Backend", manifest.transcript.backend)
    table.add_row("Word Count", str(manifest.transcript.word_count))
    table.add_row(
        "Style Blueprint",
        f"{manifest.style_blueprint.aspect_ratio} | {manifest.style_blueprint.pacing_profile} pacing | {manifest.style_blueprint.total_cuts} cuts",
    )
    table.add_row("Remotion Props", manifest.files["remotion_props"])
    table.add_row("Muse AI Payload", manifest.files["muse_payload"])
    console.print(table)


@app.command()
def doctor() -> None:
    """Check installed backends and optional AI dependencies."""
    table = Table(title="voxbridge Environment Check")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Notes")

    try:
        ff_path = get_ffmpeg_exe()
        table.add_row("FFmpeg", "OK", ff_path)
    except RuntimeError as exc:
        table.add_row("FFmpeg", "[red]MISSING[/red]", str(exc))

    checks = [
        ("yt-dlp", "yt_dlp", "Required for URL downloading"),
        ("Demucs (SOTA Vocals)", "demucs", "Optional: pip install -e '.[ai]'"),
        ("faster-whisper", "faster_whisper", "Optional: word-level timestamps"),
        ("PySceneDetect", "scenedetect", "Optional: advanced scene cut detection"),
        ("FastAPI", "fastapi", "Optional: pip install -e '.[api]'"),
    ]
    for label, mod, note in checks:
        found = importlib.util.find_spec(mod) is not None
        status = "[green]OK[/green]" if found else "[yellow]FALLBACK[/yellow]"
        table.add_row(label, status, note)

    table.add_row("ffprobe", "[green]OK[/green]" if shutil.which("ffprobe") else "[yellow]FALLBACK[/yellow]", "Uses ffmpeg stderr if absent")
    console.print(table)


if __name__ == "__main__":
    app()
