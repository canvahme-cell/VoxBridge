"""Visual, pacing, and motion style blueprint extraction."""

from __future__ import annotations

import importlib.util
import math
import re
import subprocess
from pathlib import Path

from voxbridge.schemas import SceneCut, StyleBlueprint
from voxbridge.utils.ffmpeg import get_ffmpeg_exe, probe_media


def analyze_visual_style(video_path: Path) -> StyleBlueprint:
    """Analyze resolution, aspect ratio, FPS, and scene cut pacing."""
    info = probe_media(video_path)
    width = int(info.get("width") or 1080)
    height = int(info.get("height") or 1920)
    fps = float(info.get("fps") or 30.0)
    duration = float(info.get("duration") or 0.0)
    has_video = bool(info.get("has_video"))

    aspect_ratio = _compute_aspect_ratio(width, height)

    if not has_video:
        return StyleBlueprint(
            width=width,
            height=height,
            aspect_ratio=aspect_ratio,
            fps=fps,
            duration_seconds=round(duration, 3),
            total_cuts=0,
            average_cut_duration=round(duration, 3),
            pacing_profile="medium",
            scene_cuts=[],
            backend="audio_only",
        )

    backend = "ffmpeg_scene"
    if importlib.util.find_spec("scenedetect") is not None:
        try:
            cuts = _detect_scenes_pyscenedetect(video_path, duration)
            backend = "pyscenedetect"
        except Exception:
            cuts = _detect_scenes_ffmpeg(video_path, duration)
    else:
        cuts = _detect_scenes_ffmpeg(video_path, duration)

    total_cuts = len(cuts)
    avg_cut = round(duration / max(total_cuts, 1), 3) if duration > 0 else 0.0
    if avg_cut > 0 and avg_cut <= 2.2:
        pacing = "fast"
    elif avg_cut <= 5.0:
        pacing = "medium"
    else:
        pacing = "slow"

    caption_style = "kinetic_word_highlight" if aspect_ratio == "9:16" else "clean_lower_third"

    return StyleBlueprint(
        width=width,
        height=height,
        aspect_ratio=aspect_ratio,
        fps=fps,
        duration_seconds=round(duration, 3),
        total_cuts=total_cuts,
        average_cut_duration=avg_cut,
        pacing_profile=pacing,
        scene_cuts=cuts,
        recommended_caption_style=caption_style,
        backend=backend,
    )


def _compute_aspect_ratio(width: int, height: int) -> str:
    if width <= 0 or height <= 0:
        return "9:16"
    g = math.gcd(width, height)
    rw, rh = width // g, height // g
    ratio = width / height
    if abs(ratio - 9 / 16) < 0.05:
        return "9:16"
    if abs(ratio - 16 / 9) < 0.05:
        return "16:9"
    if abs(ratio - 1.0) < 0.05:
        return "1:1"
    return f"{rw}:{rh}"


def _detect_scenes_pyscenedetect(video_path: Path, duration: float) -> list[SceneCut]:
    from scenedetect import ContentDetector, detect

    scene_list = detect(str(video_path), ContentDetector(threshold=27.0))
    cuts: list[SceneCut] = []
    for idx, (start_tc, end_tc) in enumerate(scene_list, start=1):
        s = round(start_tc.get_seconds(), 3)
        e = round(end_tc.get_seconds(), 3)
        cuts.append(SceneCut(index=idx, start=s, end=e, duration=round(max(e - s, 0.0), 3)))

    if not cuts and duration > 0:
        cuts.append(SceneCut(index=1, start=0.0, end=round(duration, 3), duration=round(duration, 3)))
    return cuts


def _detect_scenes_ffmpeg(video_path: Path, duration: float) -> list[SceneCut]:
    """Detect scene changes using FFmpeg's scene filter without extra dependencies."""
    proc = subprocess.run(
        [
            get_ffmpeg_exe(),
            "-hide_banner",
            "-i",
            str(video_path),
            "-vf",
            "select='gt(scene,0.32)',showinfo",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    timestamps = [0.0]
    for match in re.finditer(r"pts_time:(\d+(?:\.\d+)?)", proc.stderr):
        t = round(float(match.group(1)), 3)
        if t - timestamps[-1] >= 0.4:
            timestamps.append(t)

    end_time = round(duration, 3) if duration > 0 else (timestamps[-1] + 1.0)
    if end_time > timestamps[-1]:
        timestamps.append(end_time)

    cuts: list[SceneCut] = []
    for idx in range(len(timestamps) - 1):
        s, e = timestamps[idx], timestamps[idx + 1]
        cuts.append(SceneCut(index=idx + 1, start=s, end=e, duration=round(max(e - s, 0.0), 3)))

    if not cuts and duration > 0:
        cuts.append(SceneCut(index=1, start=0.0, end=round(duration, 3), duration=round(duration, 3)))
    return cuts
