import hashlib
import json
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

from .media import JOB_SECONDS
from .pipeline import VERSION, process
from .retrieval import Retrieval
from .schema import Metadata, Report
from .visual import CLIP_DIRECTORY, VisualIndex

ROOT = Path(os.getenv("VIDEOIQ_DATA", ".videoiq")).resolve()
ASR = bool(os.getenv("VIDEOIQ_WHISPER_PATH"))
CONFIG = repr(
    (
        VERSION,
        CLIP_DIRECTORY,
        os.getenv("VIDEOIQ_WHISPER_PATH"),
        sorted((key, value) for key, value in os.environ.items() if key.startswith("VIDEOIQ_MAX_")),
    )
)
ACTIVE = ("queued", "processing", "cancelling")


@contextmanager
def database():
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    conn = sqlite3.connect(ROOT / "library.sqlite")
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def initialize():
    with database() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS videos (
          id TEXT PRIMARY KEY, content_hash TEXT, name TEXT, metadata TEXT,
          language TEXT, status TEXT, created REAL, error TEXT, report TEXT
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS answers (
          video_id TEXT, created REAL, question TEXT, result TEXT
        )""")
        conn.execute("UPDATE videos SET status='queued' WHERE status='processing'")
        conn.execute("UPDATE videos SET status='cancelled' WHERE status='cancelling'")
        known = {row[0] for row in conn.execute("SELECT id FROM videos")}
        for child in ROOT.iterdir():
            if child.is_dir() and child.name.startswith("trash-"):
                video_id = child.name.removeprefix("trash-")
                if video_id in known and not (ROOT / video_id).exists():
                    child.rename(ROOT / video_id)
                else:
                    shutil.rmtree(child, ignore_errors=True)
                continue
            if child.is_dir() and (
                child.name.startswith("upload-") or (len(child.name) == 64 and child.name not in known)
            ):
                shutil.rmtree(child, ignore_errors=True)


def config_id(content_hash: str, transcript: bytes, language: str) -> str:
    return hashlib.sha256(
        (content_hash + CONFIG + language).encode() + hashlib.sha256(transcript).digest()
    ).hexdigest()


def load_row(video_id: str):
    with database() as conn:
        return conn.execute("SELECT * FROM videos WHERE id=?", (video_id,)).fetchone()


@lru_cache(maxsize=3)
def indexes(video_id: str, serialized: str) -> tuple[Report, Retrieval]:
    report = Report.model_validate_json(serialized)
    candidate = ROOT / video_id / "clip.npy"
    visual = None
    if CLIP_DIRECTORY and candidate.exists():
        try:
            visual = VisualIndex(
                candidate, [item for item in report.evidence if item.modality == "frame"], CLIP_DIRECTORY
            )
        except (ValueError, OSError):
            pass
    return report, Retrieval(report.evidence, visual)


def worker(stop: threading.Event):
    while not stop.is_set():
        with database() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT * FROM videos WHERE status='queued' ORDER BY created LIMIT 1"
            ).fetchone()
            if row:
                conn.execute("UPDATE videos SET status='processing', error=NULL WHERE id=?", (row["id"],))
        if row is None:
            stop.wait(0.2)
            continue
        execute(row, stop)


def clean_artifacts(root: Path):
    for child in root.iterdir():
        if child.is_file() and child.name not in {"video", "transcript"}:
            child.unlink(missing_ok=True)


def execute(row, stop: threading.Event):
    video_id = row["id"]
    root = ROOT / video_id
    error: str | None
    result: str | None
    status, error, result = "failed", "Processing failed. Check local tools and video compatibility.", None
    child = None
    try:
        clean_artifacts(root)
        child = subprocess.Popen(
            [sys.executable, "-m", "videoiq.store", video_id],
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=os.environ | {"OMP_THREAD_LIMIT": "2", "OPENBLAS_NUM_THREADS": "2"},
        )
        deadline = time.monotonic() + JOB_SECONDS
        while child.poll() is None:
            if load_row(video_id)["status"] == "cancelling":
                status, error = "cancelled", None
                break
            if stop.is_set():
                status, error = "queued", None
                break
            if time.monotonic() > deadline:
                error = "Processing time limit exceeded."
                break
            stop.wait(0.15)
        if child.poll() == 0 and status == "failed":
            result = (root / "report.json").read_text()
            Report.model_validate_json(result)
            status, error = "ready", None
    except (OSError, ValueError):
        pass
    finally:
        if child is not None and child.poll() is None:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()
        (root / "report.json").unlink(missing_ok=True)
        with database() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if (
                conn.execute("SELECT status FROM videos WHERE id=?", (video_id,)).fetchone()[0]
                == "cancelling"
            ):
                status, error, result = "cancelled", None, None
            if status != "ready":
                clean_artifacts(root)
                result = None
            conn.execute(
                "UPDATE videos SET status=?,error=?,report=? WHERE id=?", (status, error, result, video_id)
            )


if __name__ == "__main__":
    row = load_row(sys.argv[1])
    report = process(
        ROOT / row["id"],
        row["id"],
        Metadata.model_validate(json.loads(row["metadata"])),
        row["language"],
        ASR,
    )
    (ROOT / row["id"] / "report.json").write_text(report.model_dump_json())
