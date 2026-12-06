"""Pydantic schemas for voxbridge production bundles."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class WordTimestamp(BaseModel):
    """Single word timing for frame-accurate caption and motion syncing."""

    word: str
    start: float = Field(..., ge=0.0, description="Start time in seconds")
    end: float = Field(..., ge=0.0, description="End time in seconds")
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class TranscriptSegment(BaseModel):
    """Phrase or sentence segment with nested word-level timestamps."""

    id: int
    start: float = Field(..., ge=0.0)
    end: float = Field(..., ge=0.0)
    text: str
    words: list[WordTimestamp] = Field(default_factory=list)


class TranscriptBundle(BaseModel):
    """Full transcript and timing metadata."""

    language: Optional[str] = None
    backend: str = "none"
    word_count: int = 0
    words_per_minute: float = 0.0
    segments: list[TranscriptSegment] = Field(default_factory=list)


class SceneCut(BaseModel):
    """Detected visual cut or transition boundary."""

    index: int
    start: float = Field(..., ge=0.0)
    end: float = Field(..., ge=0.0)
    duration: float = Field(..., ge=0.0)


class StyleBlueprint(BaseModel):
    """Visual, pacing, and motion blueprint extracted from the reference video."""

    width: int = 1080
    height: int = 1920
    aspect_ratio: str = "9:16"
    fps: float = 30.0
    duration_seconds: float = 0.0
    total_cuts: int = 0
    average_cut_duration: float = 0.0
    pacing_profile: Literal["fast", "medium", "slow"] = "medium"
    scene_cuts: list[SceneCut] = Field(default_factory=list)
    recommended_caption_style: str = "kinetic_word_highlight"
    backend: str = "ffmpeg"


class AudioMetadata(BaseModel):
    """Metadata for the extracted exact voiceover track."""

    voiceover_path: str
    sample_rate: int = 44100
    channels: int = 1
    duration_seconds: float = 0.0
    loudness_lufs: float = -14.0
    isolation_backend: str = "ffmpeg_vocal_filter"
    is_cloned_voice: bool = False


class ProductionManifest(BaseModel):
    """Top-level manifest handed off to Claude Code, Remotion, or Muse AI."""

    schema_version: str = "1.0.0"
    source: str
    keyword: Optional[str] = None
    output_dir: str
    audio: AudioMetadata
    transcript: TranscriptBundle
    style_blueprint: StyleBlueprint
    files: dict[str, str] = Field(default_factory=dict)
