"""Word-level transcription and subtitle generation."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

from voxbridge.schemas import TranscriptBundle, TranscriptSegment, WordTimestamp


def transcribe_voiceover(
    voiceover_path: Path,
    audio_duration: float,
    fallback_subtitle_path: Path | None = None,
    model_size: str = "base",
) -> TranscriptBundle:
    """Extract word-level timestamps using faster-whisper, or fallback to VTT/SRT."""
    if importlib.util.find_spec("faster_whisper") is not None:
        try:
            return _transcribe_with_faster_whisper(
                voiceover_path, audio_duration, model_size=model_size
            )
        except Exception:
            pass

    if fallback_subtitle_path and fallback_subtitle_path.exists():
        return _parse_subtitle_file(fallback_subtitle_path, audio_duration)

    return TranscriptBundle(
        language=None,
        backend="none",
        word_count=0,
        words_per_minute=0.0,
        segments=[],
    )


def write_srt(bundle: TranscriptBundle, srt_path: Path) -> None:
    """Write TranscriptBundle segments to a standard .srt subtitle file."""
    lines: list[str] = []
    for idx, seg in enumerate(bundle.segments, start=1):
        lines.append(str(idx))
        lines.append(f"{_fmt_srt_time(seg.start)} --> {_fmt_srt_time(seg.end)}")
        lines.append(seg.text.strip())
        lines.append("")
    srt_path.write_text("\n".join(lines), encoding="utf-8")


def _transcribe_with_faster_whisper(
    voiceover_path: Path,
    audio_duration: float,
    model_size: str = "base",
) -> TranscriptBundle:
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    raw_segments, info = model.transcribe(
        str(voiceover_path),
        word_timestamps=True,
        vad_filter=True,
    )

    segments: list[TranscriptSegment] = []
    total_words = 0

    for idx, seg in enumerate(raw_segments, start=1):
        words: list[WordTimestamp] = []
        for w in getattr(seg, "words", None) or []:
            word_text = (w.word or "").strip()
            if not word_text:
                continue
            words.append(
                WordTimestamp(
                    word=word_text,
                    start=round(float(w.start), 3),
                    end=round(float(w.end), 3),
                    confidence=round(float(w.probability), 3)
                    if getattr(w, "probability", None) is not None
                    else None,
                )
            )
        total_words += len(words)
        segments.append(
            TranscriptSegment(
                id=idx,
                start=round(float(seg.start), 3),
                end=round(float(seg.end), 3),
                text=(seg.text or "").strip(),
                words=words,
            )
        )

    wpm = round((total_words / audio_duration) * 60.0, 1) if audio_duration > 0 else 0.0
    return TranscriptBundle(
        language=getattr(info, "language", None),
        backend=f"faster_whisper_{model_size}",
        word_count=total_words,
        words_per_minute=wpm,
        segments=segments,
    )


def _parse_subtitle_file(sub_path: Path, audio_duration: float) -> TranscriptBundle:
    content = sub_path.read_text(encoding="utf-8", errors="ignore")
    blocks = re.split(r"\r?\n\r?\n+", content.strip())
    segments: list[TranscriptSegment] = []
    total_words = 0

    time_re = re.compile(
        r"(\d{1,2}:)?(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*(\d{1,2}:)?(\d{2}):(\d{2})[.,](\d{3})"
    )

    seg_id = 0
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        match = None
        text_start_idx = 0
        for i, ln in enumerate(lines):
            m = time_re.search(ln)
            if m:
                match = m
                text_start_idx = i + 1
                break
        if not match or text_start_idx >= len(lines):
            continue

        start = _to_seconds(match.group(1), match.group(2), match.group(3), match.group(4))
        end = _to_seconds(match.group(5), match.group(6), match.group(7), match.group(8))
        raw_text = " ".join(lines[text_start_idx:])
        clean_text = re.sub(r"<[^>]+>", "", raw_text).strip()
        if not clean_text:
            continue

        seg_id += 1
        tokens = clean_text.split()
        dur = max(end - start, 0.05)
        step = dur / max(len(tokens), 1)
        words = [
            WordTimestamp(
                word=tok,
                start=round(start + idx * step, 3),
                end=round(start + (idx + 1) * step, 3),
            )
            for idx, tok in enumerate(tokens)
        ]
        total_words += len(words)
        segments.append(
            TranscriptSegment(
                id=seg_id,
                start=round(start, 3),
                end=round(end, 3),
                text=clean_text,
                words=words,
            )
        )

    wpm = round((total_words / audio_duration) * 60.0, 1) if audio_duration > 0 else 0.0
    return TranscriptBundle(
        language=None,
        backend=f"subtitle_{sub_path.suffix.lstrip('.')}",
        word_count=total_words,
        words_per_minute=wpm,
        segments=segments,
    )


def _to_seconds(h_str: str | None, m_str: str, s_str: str, ms_str: str) -> float:
    h = int(h_str.rstrip(":")) if h_str else 0
    return h * 3600 + int(m_str) * 60 + int(s_str) + int(ms_str) / 1000.0


def _fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    h = ms_total // 3_600_000
    ms_total %= 3_600_000
    m = ms_total // 60_000
    ms_total %= 60_000
    s = ms_total // 1000
    ms = ms_total % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
