"""Audio extraction + transcription for the VideoIQ Summarizer."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import whisper

_MODEL: whisper.Whisper | None = None
_MODEL_NAME = "base"


def _load_model() -> whisper.Whisper:
    global _MODEL
    if _MODEL is None:
        _MODEL = whisper.load_model(_MODEL_NAME)
    return _MODEL


def extract_audio(video_path: str) -> str:
    """Extract a 16 kHz mono WAV from the video using ffmpeg."""
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            video_path,
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            tmp.name,
        ],
        check=True,
        capture_output=True,
    )
    return tmp.name


def transcribe_video(video_path: str) -> list[dict]:
    """Return transcript segments: [{start, end, text}, ...] (times in seconds)."""
    model = _load_model()
    audio_path = extract_audio(video_path)
    result = model.transcribe(audio_path, word_timestamps=False)
    Path(audio_path).unlink(missing_ok=True)

    segments = []
    for seg in result.get("segments", []):
        segments.append(
            {
                "start": float(seg["start"]),
                "end": float(seg["end"]),
                "text": seg["text"].strip(),
            }
        )
    return segments


def segments_to_text(segments: list[dict]) -> str:
    return "\n".join(f"[{_fmt(s['start'])}] {s['text']}" for s in segments)


def _fmt(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"
