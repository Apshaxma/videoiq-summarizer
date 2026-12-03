"""Measure ASR over three original English eSpeak clips and vision over a longer loop."""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from videoiq.media import extract_audio, probe
from videoiq.pipeline import process

from .fixtures import CASES, ROOT
from .run import edits


def run():
    results = {"asr": [], "stress": {}}
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        if model := os.getenv("VIDEOIQ_WHISPER_PATH"):
            from faster_whisper import WhisperModel

            path = Path(model)
            results["whisper_files_sha256"] = {
                file.name: hashlib.sha256(file.read_bytes()).hexdigest()
                for file in path.iterdir()
                if file.is_file()
            }
            start = time.monotonic()
            recognizer = WhisperModel(
                model, device="cpu", compute_type="int8", cpu_threads=2, local_files_only=True
            )
            results["whisper_load_s"] = time.monotonic() - start
            for name, speech, *_ in CASES[:3]:
                video = ROOT / name / "video"
                meta = probe(video)
                wav = root / "sample.wav"
                start = time.monotonic()
                extract_audio(video, wav, meta)
                extraction = time.monotonic() - start
                start = time.monotonic()
                segments, _ = recognizer.transcribe(
                    str(wav), language="en", beam_size=3, vad_filter=False, condition_on_previous_text=False
                )
                segments = list(segments)
                elapsed = time.monotonic() - start
                text = " ".join(segment.text.strip() for segment in segments)
                normalized = lambda value: value.casefold().replace(".", "").split()
                results["asr"].append(
                    {
                        "name": name,
                        "expected": speech,
                        "actual": text,
                        "word_edits": edits(normalized(speech), normalized(text)),
                        "words": len(normalized(speech)),
                        "duration": meta.duration,
                        "seconds": elapsed,
                        "extraction_s": extraction,
                        "intervals": [[segment.start, segment.end] for segment in segments],
                    }
                )
        if directory := os.getenv("VIDEOIQ_CLIP_PATH"):
            results["clip_files_sha256"] = {
                str(file.relative_to(directory)): hashlib.sha256(file.read_bytes()).hexdigest()
                for file in Path(directory).rglob("*")
                if file.is_file()
            }
        source = ROOT / "silent" / "video"
        shutil.copyfile(source, root / "source.mp4")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-stream_loop",
                "14",
                "-i",
                str(root / "source.mp4"),
                "-an",
                "-c",
                "copy",
                "-f",
                "mp4",
                str(root / "video"),
            ],
            check=True,
        )
        meta = probe(root / "video")
        start = time.monotonic()
        report = process(root, "stress", meta, "en", False)
        file_bytes = sum(path.stat().st_size for path in root.iterdir() if path.is_file())
        results["stress"] = {
            "duration": meta.duration,
            "width": meta.width,
            "height": meta.height,
            "seconds": time.monotonic() - start,
            "stages": report.seconds,
            "peak_rss_bytes_including_other_stages": report.peak_rss_bytes,
            "files_bytes": file_bytes,
            "report_bytes": len(report.model_dump_json().encode()),
            "frames": sum(item.modality == "frame" for item in report.evidence),
        }
    Path("evaluation/operations-results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    run()
