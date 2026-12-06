"""Adapter that formats voxbridge output for Muse AI and external video generators."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from voxbridge.schemas import StyleBlueprint, TranscriptBundle


def build_muse_payload(
    voiceover_path: Path,
    transcript: TranscriptBundle,
    blueprint: StyleBlueprint,
    keyword: str | None = None,
) -> dict[str, Any]:
    """Generate a clean asset + visual direction payload for Muse AI."""
    topic = keyword.strip() if keyword else "the provided voiceover topic"
    visual_prompt = (
        f"Create a {blueprint.aspect_ratio} ({blueprint.width}x{blueprint.height}) "
        f"motion-graphics video about '{topic}' at {blueprint.fps} FPS. "
        f"Use the attached user-provided voiceover track verbatim as the primary audio. "
        f"Match a {blueprint.pacing_profile} visual pacing with scene transitions roughly every "
        f"{blueprint.average_cut_duration:.1f}s and {blueprint.recommended_caption_style} captions "
        f"synced to the spoken words."
    )

    return {
        "voiceover_asset": str(voiceover_path),
        "voiceover_filename": voiceover_path.name,
        "use_exact_voiceover": True,
        "keyword": keyword or "",
        "aspect_ratio": blueprint.aspect_ratio,
        "resolution": f"{blueprint.width}x{blueprint.height}",
        "fps": blueprint.fps,
        "duration_seconds": blueprint.duration_seconds,
        "pacing_profile": blueprint.pacing_profile,
        "visual_prompt": visual_prompt,
        "transcript_text": " ".join(seg.text for seg in transcript.segments).strip(),
    }
