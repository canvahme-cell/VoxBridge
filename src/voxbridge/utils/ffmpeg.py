"""FFmpeg discovery and safe subprocess helpers."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


def get_ffmpeg_exe() -> str:
    """Return system ffmpeg path or bundled imageio-ffmpeg executable."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:  # pragma: no cover - defensive fallback
        raise RuntimeError(
            "FFmpeg executable not found on PATH and imageio-ffmpeg is unavailable."
        ) from exc


def get_ffprobe_exe() -> str | None:
    """Return system ffprobe path if available."""
    return shutil.which("ffprobe")


def run_ffmpeg(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Run an ffmpeg command and raise a descriptive error on failure."""
    cmd = [get_ffmpeg_exe(), "-hide_banner", "-y", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed ({proc.returncode}): {proc.stderr.strip()}")
    return proc


def probe_media(media_path: str | Path) -> dict[str, Any]:
    """Probe width, height, fps, and duration using ffprobe or ffmpeg stderr."""
    path_str = str(media_path)
    ffprobe = get_ffprobe_exe()
    if ffprobe:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                path_str,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            return _parse_ffprobe_json(data)

    # Fallback: parse `ffmpeg -i` stderr when ffprobe is not installed.
    proc = subprocess.run(
        [get_ffmpeg_exe(), "-hide_banner", "-i", path_str],
        capture_output=True,
        text=True,
        check=False,
    )
    return _parse_ffmpeg_stderr(proc.stderr)


def _parse_ffprobe_json(data: dict[str, Any]) -> dict[str, Any]:
    duration = float(data.get("format", {}).get("duration") or 0.0)
    width, height, fps = 1080, 1920, 30.0
    has_video = False

    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video":
            has_video = True
            width = int(stream.get("width") or width)
            height = int(stream.get("height") or height)
            rate_str = stream.get("r_frame_rate") or "30/1"
            if "/" in rate_str:
                num, den = rate_str.split("/", 1)
                den_val = float(den) or 1.0
                fps = round(float(num) / den_val, 3)
            else:
                fps = float(rate_str)
            break

    return {
        "duration": duration,
        "width": width,
        "height": height,
        "fps": fps,
        "has_video": has_video,
    }


def _parse_ffmpeg_stderr(stderr: str) -> dict[str, Any]:
    duration = 0.0
    dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if dur_match:
        h, m, s = dur_match.groups()
        duration = int(h) * 3600 + int(m) * 60 + float(s)

    width, height, fps = 1080, 1920, 30.0
    has_video = False
    vid_match = re.search(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})", stderr)
    if vid_match:
        has_video = True
        width, height = int(vid_match.group(1)), int(vid_match.group(2))

    fps_match = re.search(r"(\d+(?:\.\d+)?)\s*fps", stderr)
    if fps_match:
        fps = float(fps_match.group(1))

    return {
        "duration": duration,
        "width": width,
        "height": height,
        "fps": fps,
        "has_video": has_video,
    }
