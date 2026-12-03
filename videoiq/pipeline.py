import csv
import hashlib
import io
import os
import re
import resource
import sys
import time
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageOps

from .media import MAX_FRAMES, allowed_dimensions, extract_audio, input_options, run
from .retrieval import chapters, summary
from .schema import Evidence, Metadata, Report
from .visual import CLIP_DIRECTORY, CLIP_PROVIDER, build

VERSION = "2.0.0-pipeline.1"
TIMECODE = re.compile(r"(?:(\d+):)?(\d{2}):(\d{2})[.,](\d{3})")


def clock(value: str) -> float:
    m = TIMECODE.fullmatch(value)
    if m is None:
        raise ValueError("Invalid subtitle timestamp")
    hours, minutes, seconds, millis = m.groups()
    if int(minutes) >= 60 or int(seconds) >= 60:
        raise ValueError("Invalid subtitle timestamp")
    return int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds) + int(millis) / 1000


def evidence(video_id, modality, start, end, provider, text="", frame=None, details=None):
    key = hashlib.sha256(repr((video_id, modality, start, end, provider, text, frame)).encode()).hexdigest()
    return Evidence(
        id=key[:24],
        video_id=video_id,
        modality=modality,
        start=float(start),
        end=float(end),
        provider=provider,
        text=text,
        frame=frame,
        details=details or {},
    )


def subtitles(path: Path, video_id: str, duration: float) -> list[Evidence]:
    raw = path.read_text(encoding="utf-8-sig").strip()
    result = {}
    for block in re.split(r"\n[ \t]*\n", raw):
        if block.startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        lines = block.splitlines()
        i = next((i for i, line in enumerate(lines[:2]) if " --> " in line), None)
        if i is None:
            raise ValueError("Expected SRT or WebVTT cues")
        first, last = lines[i].split(" --> ", 1)
        start, end = clock(first.strip()), clock(last.strip().split()[0])
        value = " ".join(lines[i + 1 :]).strip()
        if not value or len(value) > 4000 or not 0 <= start < end <= duration + 0.05:
            raise ValueError("Subtitle cue exceeds the video or text bounds")
        item = evidence(video_id, "speech", start, min(end, duration), "imported subtitles", value)
        result[item.id] = item
        if len(result) > 4000:
            raise ValueError("Too many subtitle cues")
    if not result:
        raise ValueError("Transcript contains no usable cues")
    return sorted(result.values(), key=lambda item: item.start)


def recognize(path: Path, root: Path, meta: Metadata, video_id: str, language: str) -> list[Evidence]:
    from faster_whisper import WhisperModel  # type: ignore[import-not-found,import-untyped]

    model_path = Path(os.environ["VIDEOIQ_WHISPER_PATH"]).resolve(strict=True)
    if not model_path.is_dir() or any(
        not (model_path / name).is_file() for name in ("config.json", "model.bin", "tokenizer.json")
    ):
        raise ValueError("Faster Whisper requires a complete local snapshot")
    target = root / "audio.wav"
    try:
        extract_audio(path, target, meta)
        model = WhisperModel(
            str(model_path), device="cpu", compute_type="int8", cpu_threads=2, local_files_only=True
        )
        segments, info = model.transcribe(
            str(target),
            language=language or None,
            beam_size=3,
            vad_filter=False,
            condition_on_previous_text=False,
        )
        items = {}
        for segment in segments:
            start, end = max(0.0, segment.start), min(meta.duration, segment.end)
            if start < end and segment.text.strip():
                item = evidence(
                    video_id,
                    "speech",
                    start,
                    end,
                    f"faster-whisper/{model_path.name}",
                    segment.text.strip(),
                    details={"language": info.language, "avg_logprob": segment.avg_logprob},
                )
                items[item.id] = item
        return list(items.values())
    finally:
        target.unlink(missing_ok=True)


def fingerprint(image: Image.Image) -> np.ndarray:
    mini = np.asarray(image.convert("L").resize((9, 8)), dtype=np.int16)
    return (mini[:, 1:] > mini[:, :-1]).ravel()


def histogram(image: Image.Image) -> np.ndarray:
    pixels = np.asarray(image.resize((48, 32)), dtype=np.int32) // 64
    bins = pixels[:, :, 0] * 16 + pixels[:, :, 1] * 4 + pixels[:, :, 2]
    return np.bincount(bins.ravel(), minlength=64) / bins.size


def frames(path: Path, root: Path, meta: Metadata, video_id: str):
    items: list[Evidence] = []
    shots: list[float] = []
    previous = previous_hash = None
    last_sample = last_saved = float("-inf")
    period = max(4.0, meta.duration / max(1, MAX_FRAMES // 2))
    with av.open(str(path), format=meta.container, options=input_options(meta.container)) as video:
        stream = next(
            s for s in video.streams.video if not s.disposition & av.stream.Disposition.attached_pic
        )
        stream.codec_context.thread_count = 2
        for frame in video.decode(stream):
            if not allowed_dimensions(frame.width, frame.height):
                raise ValueError("Decoded frame exceeds the resolution limit")
            if frame.pts is None or frame.time_base is None:
                continue
            stamp = round(float(frame.pts * frame.time_base) - meta.origin, 6)
            if stamp < -0.05 or stamp > meta.duration or stamp < last_sample + 0.20:
                continue
            stamp = max(0.0, stamp)
            last_sample = stamp
            rgb = frame.to_image()
            if meta.rotation:
                rgb = rgb.rotate(meta.rotation, expand=True)
            rgb.thumbnail((1280, 720))
            hist = histogram(rgb)
            dif = float(np.abs(hist - previous).sum()) / 2 if previous is not None else 1.0
            previous = hist
            cut = dif >= 0.37
            if cut and (not shots or stamp - shots[-1] >= 0.5):
                shots.append(stamp)
            if len(items) >= MAX_FRAMES or (not cut and stamp - last_saved < period):
                continue
            pattern = fingerprint(rgb)
            if not cut and previous_hash is not None and int(np.count_nonzero(pattern != previous_hash)) <= 2:
                continue
            if np.asarray(rgb.resize((24, 16))).max() < 18:
                continue
            name = f"frame-{len(items):04d}.jpg"
            rgb.save(root / name, quality=87)
            digest = hashlib.sha256((root / name).read_bytes()).hexdigest()
            items.append(
                evidence(
                    video_id,
                    "frame",
                    stamp,
                    stamp,
                    "PyAV / RGB histogram + dHash",
                    frame=name,
                    details={
                        "width": rgb.width,
                        "height": rgb.height,
                        "sha256": digest,
                        "shot_start": shots[-1] if shots else 0,
                    },
                )
            )
            last_saved, previous_hash = stamp, pattern
    if not items and last_sample == float("-inf"):
        raise ValueError("No frames with usable presentation timestamps")
    return items, shots


def ocr_frame(root: Path, frame: Evidence) -> Evidence | None:
    buffer = io.BytesIO()
    with Image.open(root / str(frame.frame)) as image:
        gray = ImageOps.autocontrast(ImageOps.grayscale(image))
        if gray.width < 1000:
            gray = gray.resize((gray.width * 2, gray.height * 2))
        gray.save(buffer, format="PNG")
    input_path = root / "ocr-input.png"
    input_path.write_bytes(buffer.getvalue())
    try:
        raw = run(["tesseract", str(input_path), "stdout", "-l", "eng", "--psm", "11", "tsv"], 15)
    finally:
        input_path.unlink(missing_ok=True)
    rows = [row for row in csv.DictReader(io.StringIO(raw.decode()), delimiter="\t") if row["text"].strip()]
    words = [row["text"].strip() for row in rows if float(row["conf"]) >= 30]
    if not words:
        return None
    return evidence(
        frame.video_id,
        "ocr",
        frame.start,
        frame.end,
        "Tesseract eng PSM 11",
        " ".join(words),
        frame.frame,
        {
            "raw_tsv": raw.decode(),
            "coordinate_width": gray.width,
            "coordinate_height": gray.height,
            "frame_id": frame.id,
            "min_word_confidence": 30,
        },
    )


def process(root: Path, video_id: str, meta: Metadata, language: str, asr: bool) -> Report:
    start = time.monotonic()
    path = root / "video"
    frame_items, shots = frames(path, root, meta, video_id)
    frame_end = time.monotonic()
    limitations = [
        "Sparse frame samples and literal excerpts.",
        "Visual appearance requires human inspection.",
    ]
    visible: list[Evidence] = []
    try:
        run(["tesseract", "--version"], 5)
        for frame in frame_items:
            item = ocr_frame(root, frame)
            if item and (
                not visible
                or (
                    item.text.casefold() != visible[-1].text.casefold()
                    or item.start - visible[-1].start >= 12
                )
            ):
                visible.append(item)
    except ValueError:
        limitations.append("OCR unavailable or partial on this run.")
    ocr_end = time.monotonic()
    if (root / "transcript").exists():
        speaking = subtitles(root / "transcript", video_id, meta.duration)
        limitations.append("Speech evidence uses an operator-imported transcript.")
    elif meta.audio_codec and asr:
        speaking = recognize(path, root, meta, video_id, language)
    else:
        speaking = []
        if meta.audio_codec:
            limitations.append("Audio is present. Local speech inference was not configured.")
    evidence_list = sorted(frame_items + visible + speaking, key=lambda item: (item.start, item.id))
    audio_end = time.monotonic()
    if CLIP_DIRECTORY and frame_items:
        try:
            build(root, frame_items, CLIP_DIRECTORY)
            for item in frame_items:
                item.details["embedding_provider"] = CLIP_PROVIDER
        except Exception:  # noqa: BLE001 - optional runtime boundary
            (root / "clip.npy").unlink(missing_ok=True)
            limitations.append("Optional CLIP index unavailable. Text evidence remains searchable.")
    embedding_end = time.monotonic()
    sections = chapters(evidence_list, shots, meta.duration)
    overview, highlights = summary(evidence_list, sections)
    return Report(
        video_id=video_id,
        duration=meta.duration,
        evidence=evidence_list,
        shots=shots,
        chapters=sections,
        overview=overview,
        highlights=highlights,
        limitations=limitations,
        seconds={
            "frames": frame_end - start,
            "ocr": ocr_end - frame_end,
            "speech": audio_end - ocr_end,
            "embeddings": embedding_end - audio_end,
            "total": time.monotonic() - start,
        },
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if sys.platform == "darwin" else 1024),
    )
