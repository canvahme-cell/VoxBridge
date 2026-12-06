"""Main orchestration pipeline for voxbridge."""

from __future__ import annotations

import json
from pathlib import Path

from voxbridge.adapters.muse import build_muse_payload
from voxbridge.adapters.remotion import build_remotion_props
from voxbridge.core.downloader import ingest_media
from voxbridge.core.separator import isolate_exact_voice
from voxbridge.core.style_analyzer import analyze_visual_style
from voxbridge.core.transcriber import transcribe_voiceover, write_srt
from voxbridge.schemas import ProductionManifest


def run_extraction_pipeline(
    source: str,
    output_dir: str | Path,
    keyword: str | None = None,
    whisper_model: str = "base",
    prefer_demucs: bool = True,
    cache_dir: str | Path | None = None,
) -> ProductionManifest:
    """Run the full exact-voice and visual-blueprint extraction pipeline."""
    out_path = Path(output_dir).expanduser().resolve()
    out_path.mkdir(parents=True, exist_ok=True)

    # 1. Ingest reference video/audio
    ingested = ingest_media(
        source=source,
        cache_dir=Path(cache_dir).expanduser().resolve() if cache_dir else None,
    )

    # 2. Extract exact clean voiceover (no voice cloning)
    voiceover_path = out_path / "exact_voiceover.wav"
    audio_meta = isolate_exact_voice(
        raw_audio_path=ingested.raw_audio_path,
        output_wav_path=voiceover_path,
        prefer_demucs=prefer_demucs,
    )

    # 3. Generate word-level timestamps & SRT
    transcript = transcribe_voiceover(
        voiceover_path=voiceover_path,
        audio_duration=audio_meta.duration_seconds,
        fallback_subtitle_path=ingested.subtitle_path,
        model_size=whisper_model,
    )
    timestamps_path = out_path / "timestamps.json"
    timestamps_path.write_text(
        transcript.model_dump_json(indent=2), encoding="utf-8"
    )
    srt_path = out_path / "subtitles.srt"
    write_srt(transcript, srt_path)

    # 4. Extract visual & pacing style blueprint
    blueprint = analyze_visual_style(ingested.video_path)
    blueprint_path = out_path / "style_blueprint.json"
    blueprint_path.write_text(
        blueprint.model_dump_json(indent=2), encoding="utf-8"
    )

    # 5. Build agent-ready handoff payloads (Remotion + Muse AI)
    remotion_props_path = out_path / "remotion_props.json"
    remotion_props = build_remotion_props(
        voiceover_path=voiceover_path,
        transcript=transcript,
        blueprint=blueprint,
        keyword=keyword,
    )
    remotion_props_path.write_text(
        json.dumps(remotion_props, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    muse_payload_path = out_path / "muse_payload.json"
    muse_payload = build_muse_payload(
        voiceover_path=voiceover_path,
        transcript=transcript,
        blueprint=blueprint,
        keyword=keyword,
    )
    muse_payload_path.write_text(
        json.dumps(muse_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # 6. Write top-level manifest.json
    manifest = ProductionManifest(
        source=source,
        keyword=keyword,
        output_dir=str(out_path),
        audio=audio_meta,
        transcript=transcript,
        style_blueprint=blueprint,
        files={
            "voiceover": str(voiceover_path),
            "timestamps": str(timestamps_path),
            "subtitles": str(srt_path),
            "style_blueprint": str(blueprint_path),
            "remotion_props": str(remotion_props_path),
            "muse_payload": str(muse_payload_path),
        },
    )
    manifest_path = out_path / "manifest.json"
    manifest_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    return manifest
