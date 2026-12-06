"""Video/audio ingestion with SHA-256 caching for URLs and local files."""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path

from voxbridge.utils.ffmpeg import get_ffmpeg_exe, run_ffmpeg


@dataclass
class IngestedMedia:
    """Result of ingesting a reference URL or local file."""

    source: str
    video_path: Path
    raw_audio_path: Path
    subtitle_path: Path | None = None
    from_cache: bool = False


def is_url(source: str) -> bool:
    """Return True if source looks like an HTTP(S) URL."""
    lowered = source.strip().lower()
    return lowered.startswith("http://") or lowered.startswith("https://")


def ingest_media(
    source: str,
    cache_dir: Path | None = None,
) -> IngestedMedia:
    """Download a public URL via yt-dlp or copy/prepare a local video/audio file.

    Extracts a standardized 44.1kHz stereo WAV (`raw_audio.wav`) for downstream
    vocal separation and keeps the video file for visual style analysis.
    """
    cache_root = cache_dir or (Path.cwd() / ".voxbridge_cache")
    cache_root.mkdir(parents=True, exist_ok=True)

    source_hash = hashlib.sha256(source.strip().encode("utf-8")).hexdigest()[:16]
    entry_dir = cache_root / source_hash
    entry_dir.mkdir(parents=True, exist_ok=True)

    raw_audio = entry_dir / "raw_audio.wav"
    cached_video = _find_cached_video(entry_dir)
    cached_sub = _find_cached_subtitle(entry_dir)

    if raw_audio.exists() and cached_video is not None:
        return IngestedMedia(
            source=source,
            video_path=cached_video,
            raw_audio_path=raw_audio,
            subtitle_path=cached_sub,
            from_cache=True,
        )

    if is_url(source):
        video_path, subtitle_path = _download_with_ytdlp(source, entry_dir)
    else:
        src_path = Path(source).expanduser().resolve()
        if not src_path.exists():
            raise FileNotFoundError(f"Source file not found: {source}")
        video_path = entry_dir / f"source{src_path.suffix}"
        if not video_path.exists():
            shutil.copy2(src_path, video_path)
        subtitle_path = None

    # Extract standardized 44.1kHz stereo PCM WAV for vocal separation
    run_ffmpeg(
        [
            "-i",
            str(video_path),
            "-vn",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(raw_audio),
        ]
    )

    return IngestedMedia(
        source=source,
        video_path=video_path,
        raw_audio_path=raw_audio,
        subtitle_path=subtitle_path,
        from_cache=False,
    )


def _download_with_ytdlp(url: str, target_dir: Path) -> tuple[Path, Path | None]:
    import yt_dlp

    out_tmpl = str(target_dir / "source.%(ext)s")
    base_opts = {
        "outtmpl": out_tmpl,
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "merge_output_format": "mp4",
        "ffmpeg_location": get_ffmpeg_exe(),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    with yt_dlp.YoutubeDL(base_opts) as ydl:
        ydl.download([url])

    # Best-effort subtitle fetch (YouTube may rate-limit auto-subs with HTTP 429)
    sub_opts = {
        "outtmpl": out_tmpl,
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitlesformat": "vtt/srt/best",
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "ignoreerrors": True,
    }
    try:
        with yt_dlp.YoutubeDL(sub_opts) as ydl:
            ydl.download([url])
    except Exception:
        pass

    video_path = _find_cached_video(target_dir)
    if video_path is None:
        raise RuntimeError(f"yt-dlp completed but no media file was found in {target_dir}")

    return video_path, _find_cached_subtitle(target_dir)


def _find_cached_video(entry_dir: Path) -> Path | None:
    for ext in (".mp4", ".mkv", ".webm", ".mov", ".m4a", ".mp3", ".wav"):
        candidates = sorted(entry_dir.glob(f"source*{ext}"))
        if candidates:
            return candidates[0]
    return None


def _find_cached_subtitle(entry_dir: Path) -> Path | None:
    for ext in (".srt", ".vtt"):
        candidates = sorted(entry_dir.glob(f"source*{ext}"))
        if candidates:
            return candidates[0]
    return None
