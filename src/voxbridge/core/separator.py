"""Exact vocal isolation and studio mastering (zero voice cloning)."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

from voxbridge.schemas import AudioMetadata
from voxbridge.utils.ffmpeg import probe_media, run_ffmpeg


def isolate_exact_voice(
    raw_audio_path: Path,
    output_wav_path: Path,
    prefer_demucs: bool = True,
) -> AudioMetadata:
    """Isolate the exact human voice from background music/noise and normalize it.

    Backend priority:
      1. Demucs (`htdemucs`) if installed in the active Python environment.
      2. FFmpeg vocal-bandpass + FFT denoiser + EBU R128 loudness normalization (-14 LUFS).
    """
    output_wav_path.parent.mkdir(parents=True, exist_ok=True)
    temp_vocals = output_wav_path.parent / "_vocals_raw.wav"

    backend_used = "ffmpeg_vocal_filter"
    if prefer_demucs and importlib.util.find_spec("demucs") is not None:
        try:
            _run_demucs_vocals(raw_audio_path, temp_vocals)
            backend_used = "demucs_htdemucs"
        except Exception:
            _run_ffmpeg_vocal_filter(raw_audio_path, temp_vocals)
    else:
        _run_ffmpeg_vocal_filter(raw_audio_path, temp_vocals)

    # Master to broadcast-ready 44.1kHz mono PCM WAV (-14 LUFS)
    run_ffmpeg(
        [
            "-i",
            str(temp_vocals),
            "-ac",
            "1",
            "-ar",
            "44100",
            "-af",
            "highpass=f=80,afftdn=nf=-25,loudnorm=I=-14:TP=-1.5:LRA=11",
            "-acodec",
            "pcm_s16le",
            str(output_wav_path),
        ]
    )

    if temp_vocals.exists():
        temp_vocals.unlink()

    info = probe_media(output_wav_path)
    return AudioMetadata(
        voiceover_path=str(output_wav_path),
        sample_rate=44100,
        channels=1,
        duration_seconds=round(float(info.get("duration") or 0.0), 3),
        loudness_lufs=-14.0,
        isolation_backend=backend_used,
        is_cloned_voice=False,
    )


def _run_demucs_vocals(raw_audio_path: Path, target_vocals: Path) -> None:
    demucs_out = target_vocals.parent / "_demucs_tmp"
    demucs_out.mkdir(parents=True, exist_ok=True)
    try:
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "demucs",
                "--two-stems=vocals",
                "-n",
                "htdemucs",
                "-o",
                str(demucs_out),
                str(raw_audio_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Demucs failed: {proc.stderr.strip()}")

        vocals_candidates = list(demucs_out.rglob("vocals.wav"))
        if not vocals_candidates:
            raise RuntimeError("Demucs finished without producing vocals.wav")
        shutil.copy2(vocals_candidates[0], target_vocals)
    finally:
        shutil.rmtree(demucs_out, ignore_errors=True)


def _run_ffmpeg_vocal_filter(raw_audio_path: Path, target_vocals: Path) -> None:
    """CPU-fast vocal isolation using bandpass + spectral denoising + dynamic norm."""
    run_ffmpeg(
        [
            "-i",
            str(raw_audio_path),
            "-af",
            "highpass=f=90,lowpass=f=7500,afftdn=nf=-22,dynaudnorm=f=150:g=15",
            "-acodec",
            "pcm_s16le",
            str(target_vocals),
        ]
    )
