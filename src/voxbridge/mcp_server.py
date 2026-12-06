"""MCP Server exposing voxbridge to Claude Code, Antigravity, Cursor, and Windsurf."""

from __future__ import annotations

import importlib.util
from typing import Any

from mcp.server.fastmcp import FastMCP

from voxbridge.core.pipeline import run_extraction_pipeline
from voxbridge.utils.ffmpeg import get_ffmpeg_exe

mcp = FastMCP("voxbridge")


@mcp.tool()
def extract_voice_and_style(
    source: str,
    keyword: str = "",
    output_dir: str = "./bundles/latest",
    whisper_model: str = "base",
    prefer_demucs: bool = True,
) -> dict[str, Any]:
    """Extract the exact clean voiceover (no voice cloning), word timestamps, and visual style blueprint.

    Args:
        source: Public video URL (YouTube, Facebook, etc.) or local file path.
        keyword: Target topic/keyword for the downstream video generation agent.
        output_dir: Directory where exact_voiceover.wav and JSON blueprints will be saved.
        whisper_model: faster-whisper model size (tiny, base, small, medium).
        prefer_demucs: Use Demucs stem separation if installed; falls back to FFmpeg filter.
    """
    manifest = run_extraction_pipeline(
        source=source,
        output_dir=output_dir,
        keyword=keyword or None,
        whisper_model=whisper_model,
        prefer_demucs=prefer_demucs,
    )
    return manifest.model_dump()


@mcp.tool()
def check_environment() -> dict[str, Any]:
    """Report available audio/video extraction backends in the current environment."""
    return {
        "ffmpeg": get_ffmpeg_exe(),
        "yt_dlp": importlib.util.find_spec("yt_dlp") is not None,
        "demucs": importlib.util.find_spec("demucs") is not None,
        "faster_whisper": importlib.util.find_spec("faster_whisper") is not None,
        "scenedetect": importlib.util.find_spec("scenedetect") is not None,
    }


def main() -> None:
    """Run the voxbridge MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
