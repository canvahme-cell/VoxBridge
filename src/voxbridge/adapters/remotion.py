"""Adapter that formats voxbridge output for Claude Code + Remotion compositions."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from voxbridge.schemas import StyleBlueprint, TranscriptBundle


def build_remotion_props(
    voiceover_path: Path,
    transcript: TranscriptBundle,
    blueprint: StyleBlueprint,
    keyword: str | None = None,
) -> dict[str, Any]:
    """Generate a Remotion-compatible inputProps dictionary."""
    fps = int(round(blueprint.fps or 30.0))
    duration_sec = blueprint.duration_seconds or 1.0
    duration_in_frames = max(1, int(round(duration_sec * fps)))

    words_flat = [
        {
            "word": w.word,
            "startFrame": int(round(w.start * fps)),
            "endFrame": max(int(round(w.start * fps)) + 1, int(round(w.end * fps))),
            "startSec": w.start,
            "endSec": w.end,
        }
        for seg in transcript.segments
        for w in seg.words
    ]

    scenes = [
        {
            "index": cut.index,
            "startFrame": int(round(cut.start * fps)),
            "endFrame": max(int(round(cut.start * fps)) + 1, int(round(cut.end * fps))),
            "durationSec": cut.duration,
        }
        for cut in blueprint.scene_cuts
    ]

    return {
        "composition": {
            "width": blueprint.width,
            "height": blueprint.height,
            "fps": fps,
            "durationInFrames": duration_in_frames,
            "aspectRatio": blueprint.aspect_ratio,
        },
        "keyword": keyword or "",
        "audio": {
            "voiceoverPath": str(voiceover_path),
            "voiceoverFilename": voiceover_path.name,
            "isExactOriginalVoice": True,
        },
        "style": {
            "pacingProfile": blueprint.pacing_profile,
            "averageCutDurationSec": blueprint.average_cut_duration,
            "captionStyle": blueprint.recommended_caption_style,
        },
        "scenes": scenes,
        "words": words_flat,
    }
