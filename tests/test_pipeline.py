"""End-to-end tests for voxbridge extraction pipeline and adapters."""

from __future__ import annotations

import json
from pathlib import Path

from voxbridge.core.pipeline import run_extraction_pipeline
from voxbridge.core.transcriber import _parse_subtitle_file
from voxbridge.utils.ffmpeg import run_ffmpeg


def test_end_to_end_local_video_pipeline(tmp_path: Path) -> None:
    """Generate a synthetic 9:16 video with audio and run the full pipeline."""
    sample_video = tmp_path / "sample_reel.mp4"
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=720x1280:d=2.0:r=30",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=2.0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(sample_video),
        ]
    )

    out_dir = tmp_path / "bundle"
    cache_dir = tmp_path / "cache"

    manifest = run_extraction_pipeline(
        source=str(sample_video),
        output_dir=out_dir,
        keyword="AI Agents 2026",
        prefer_demucs=False,
        cache_dir=cache_dir,
    )

    assert manifest.keyword == "AI Agents 2026"
    assert manifest.audio.is_cloned_voice is False
    assert manifest.audio.duration_seconds > 1.5
    assert manifest.style_blueprint.aspect_ratio == "9:16"
    assert manifest.style_blueprint.width == 720
    assert manifest.style_blueprint.height == 1280

    # Verify all bundle artifacts exist and are valid JSON
    for key in ("voiceover", "timestamps", "subtitles", "style_blueprint", "remotion_props", "muse_payload"):
        assert Path(manifest.files[key]).exists(), f"Missing output file: {key}"

    remotion_props = json.loads(Path(manifest.files["remotion_props"]).read_text(encoding="utf-8"))
    assert remotion_props["audio"]["isExactOriginalVoice"] is True
    assert remotion_props["composition"]["aspectRatio"] == "9:16"
    assert remotion_props["keyword"] == "AI Agents 2026"

    muse_payload = json.loads(Path(manifest.files["muse_payload"]).read_text(encoding="utf-8"))
    assert muse_payload["use_exact_voiceover"] is True
    assert "AI Agents 2026" in muse_payload["visual_prompt"]


def test_subtitle_fallback_parser(tmp_path: Path) -> None:
    """Verify VTT/SRT fallback parser produces word-level timestamps."""
    srt_file = tmp_path / "sample.srt"
    srt_file.write_text(
        "1\n00:00:00,000 --> 00:00:01,500\nHello world from voxbridge\n",
        encoding="utf-8",
    )
    bundle = _parse_subtitle_file(srt_file, audio_duration=2.0)
    assert bundle.word_count == 4
    assert len(bundle.segments) == 1
    assert [w.word for w in bundle.segments[0].words] == ["Hello", "world", "from", "voxbridge"]
