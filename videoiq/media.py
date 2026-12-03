import json
import math
import os
import re
import subprocess
from fractions import Fraction
from pathlib import Path

from .schema import Metadata

MAX_BYTES = int(os.getenv("VIDEOIQ_MAX_BYTES", str(256 * 1024**2)))
MAX_DURATION = float(os.getenv("VIDEOIQ_MAX_DURATION", "1800"))
MAX_PIXELS = int(os.getenv("VIDEOIQ_MAX_PIXELS", str(3840 * 2160)))
MAX_FRAMES = int(os.getenv("VIDEOIQ_MAX_FRAMES", "96"))
MAX_AUDIO = float(os.getenv("VIDEOIQ_MAX_AUDIO", "1800"))
JOB_SECONDS = int(os.getenv("VIDEOIQ_JOB_SECONDS", "900"))
MAX_DISK = int(os.getenv("VIDEOIQ_MAX_DISK", str(2 * 1024**3)))
FFMPEG_MAX_ALLOCATION = str(256 * 1024**2)
LANGUAGE = re.compile(r"^[a-z]{2,3}$")
VIDEO_CODECS = {"h264", "hevc", "mpeg4", "vp8", "vp9", "av1", "mjpeg"}
AUDIO_CODECS = {"aac", "opus", "vorbis", "mp3", "pcm_s16le", "flac", "ac3"}


def run(args: list[str], timeout: int = 30) -> bytes:
    try:
        return subprocess.run(
            args,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"{args[0]} could not complete within the media budget") from exc


def signature(path: Path) -> str:
    with path.open("rb") as stream:
        header = stream.read(16)
    if header[4:8] == b"ftyp":
        return "mov"
    if header.startswith(b"\x1a\x45\xdf\xa3"):
        return "matroska"
    if header.startswith(b"RIFF") and header[8:12] == b"AVI ":
        return "avi"
    raise ValueError("Unsupported or missing video file signature")


def input_options(container: str) -> dict[str, str]:
    options = {"protocol_whitelist": "file"}
    if container == "mov":
        options.update(enable_drefs="0", use_absolute_path="0")
    return options


def input_flags(container: str) -> list[str]:
    return [word for name, value in input_options(container).items() for word in (f"-{name}", value)]


def allowed_dimensions(width: int, height: int) -> bool:
    return 0 < min(width, height) and max(width, height) <= 4096 and width * height <= MAX_PIXELS


def probe(path: Path, mime: str = "application/octet-stream") -> Metadata:
    if not 0 < path.stat().st_size <= MAX_BYTES:
        raise ValueError("Video size is outside the upload limit")
    kind = signature(path)
    mime_types = {
        "mov": {"video/mp4", "video/quicktime", "video/x-m4v"},
        "matroska": {"video/webm", "video/x-matroska", "video/matroska"},
        "avi": {"video/x-msvideo", "video/avi"},
    }
    if mime not in mime_types[kind] | {"application/octet-stream", ""}:
        raise ValueError("Content type does not match the video container")
    raw = run(
        [
            "ffprobe",
            "-max_alloc",
            FFMPEG_MAX_ALLOCATION,
            "-v",
            "error",
            *input_flags(kind),
            "-f",
            kind,
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ]
    )
    return metadata(json.loads(raw), kind)


def metadata(data: dict, kind: str) -> Metadata:
    streams = data.get("streams", [])
    videos = [
        s
        for s in streams
        if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")
    ]
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if len(streams) > 8 or len(videos) != 1:
        raise ValueError("Expected one video stream and no more than eight total streams")
    video = videos[0]
    form = data.get("format", {})
    if kind not in form.get("format_name", "").split(","):
        raise ValueError("Container does not match its signature")
    try:
        duration = float(form["duration"])
        origin = float(form.get("start_time", 0))
        width, height = int(video["width"]), int(video["height"])
        avg = video.get("avg_frame_rate", "0/0")
        nominal = video.get("r_frame_rate", "0/0")
        fps = float(Fraction(avg if avg not in {"0/0", "0/1"} else nominal))
        rotation = int(next((s["rotation"] for s in video.get("side_data_list", []) if "rotation" in s), 0))
    except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
        raise ValueError("Required video metadata is missing or invalid") from exc
    video_codec = video.get("codec_name", "")
    audio_codec = audio.get("codec_name") if audio else None
    if (
        video_codec not in VIDEO_CODECS
        or (audio and audio_codec not in AUDIO_CODECS)
        or not 0 < duration <= MAX_DURATION
        or not math.isfinite(origin)
        or not 0 < fps <= 120
        or not allowed_dimensions(width, height)
    ):
        raise ValueError("Codec, duration, resolution or frame rate is outside supported limits")
    return Metadata(
        duration=duration,
        width=width,
        height=height,
        fps=fps,
        container=kind,
        video_codec=video_codec,
        audio_codec=audio_codec,
        origin=origin,
        rotation=rotation,
        variable_rate=avg != nominal,
    )


def extract_audio(path: Path, target: Path, meta: Metadata) -> None:
    # Preserve the common container timeline, padding an initial audio offset with silence.
    run(
        [
            "ffmpeg",
            "-max_alloc",
            FFMPEG_MAX_ALLOCATION,
            "-nostdin",
            "-v",
            "error",
            "-y",
            *input_flags(meta.container),
            "-f",
            meta.container,
            "-copyts",
            "-start_at_zero",
            "-threads",
            "2",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-vn",
            "-af",
            "aresample=16000:async=1:first_pts=0",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            "-t",
            str(min(MAX_AUDIO, meta.duration)),
            str(target),
        ],
        timeout=min(JOB_SECONDS, 180),
    )
