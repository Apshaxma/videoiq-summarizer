import asyncio
import fcntl
import hashlib
import shutil
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import unquote

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from .media import LANGUAGE, MAX_BYTES, MAX_DISK, probe
from .pipeline import subtitles
from .retrieval import validate_answer
from .schema import Answer, Metadata, Question, Report
from .store import ACTIVE, ROOT, config_id, database, indexes, initialize, load_row, worker

STATIC = Path(__file__).parent / "static"
SPOOL = threading.Lock()
SUBTITLE_LIMIT = 256 * 1024
ARTIFACT_RESERVE = 192 * 1024**2


class Video(BaseModel):
    id: str
    name: str
    metadata: Metadata
    status: Literal["queued", "processing", "ready", "failed", "cancelling", "cancelled"]
    error: str | None


@asynccontextmanager
async def lifespan(_app):
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (ROOT / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        initialize()
        stop = threading.Event()
        thread = threading.Thread(target=worker, args=(stop,), daemon=True)
        thread.start()
        try:
            yield
        finally:
            stop.set()
            thread.join()


app = FastAPI(title="VideoIQ", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
app.mount("/assets", StaticFiles(directory=STATIC), name="assets")


@app.middleware("http")
async def local_boundary(request: Request, call_next):
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        return Response(status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    response.headers["Cache-Control"] = "no-store"
    return response


def video_from(row) -> Video:
    return Video(
        id=row["id"],
        name=row["name"],
        metadata=Metadata.model_validate_json(row["metadata"]),
        status=row["status"],
        error=row["error"],
    )


def require(video_id: str):
    row = load_row(video_id)
    if row is None:
        raise HTTPException(404, "Video not found")
    return row


def ready(video_id: str):
    row = require(video_id)
    if row["status"] != "ready":
        raise HTTPException(409, "Processing is incomplete")
    return indexes(video_id, row["report"])


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/videos")
def library() -> list[Video]:
    with database() as conn:
        return [
            video_from(row)
            for row in conn.execute("SELECT id,name,metadata,status,error FROM videos ORDER BY created DESC")
        ]


def disk_usage() -> int:
    return sum(path.stat().st_size for path in ROOT.rglob("*") if path.is_file())


@app.post("/videos", status_code=202)
async def ingest(
    request: Request,
    x_video_name: Annotated[str, Header(max_length=512)] = "Video",
    x_subtitle_bytes: Annotated[int, Header(ge=0, le=SUBTITLE_LIMIT)] = 0,
    x_language: Annotated[str, Header(max_length=3)] = "",
) -> Video:
    if x_language and not LANGUAGE.fullmatch(x_language):
        raise HTTPException(422, "Expected a lowercase language code")
    if not SPOOL.acquire(blocking=False):
        raise HTTPException(429, "An upload is already in progress")
    folder = None
    try:
        used, free = await run_in_threadpool(lambda: (disk_usage(), shutil.disk_usage(ROOT).free))
        with database() as conn:
            pending = conn.execute("SELECT count(*) FROM videos WHERE status IN (?,?,?)", ACTIVE).fetchone()[
                0
            ]
        budget = min(MAX_BYTES, min(MAX_DISK - used, free) - ARTIFACT_RESERVE * (pending + 1))
        if budget <= 0:
            raise HTTPException(507, "Insufficient storage budget")
        folder = Path(tempfile.mkdtemp(prefix="upload-", dir=ROOT))
        digest = hashlib.sha256()
        size = 0
        transcript = bytearray()
        try:
            async with asyncio.timeout(120):
                with (folder / "video").open("wb") as output:
                    async for chunk in request.stream():
                        remaining = x_subtitle_bytes - len(transcript)
                        if remaining:
                            transcript.extend(chunk[:remaining])
                            chunk = chunk[remaining:]
                        size += len(chunk)
                        if size > budget:
                            raise HTTPException(413, "Upload exceeds the available byte budget")
                        digest.update(chunk)
                        output.write(chunk)
        except TimeoutError as exc:
            raise HTTPException(408, "Upload time limit exceeded") from exc
        if len(transcript) != x_subtitle_bytes:
            raise HTTPException(422, "Incomplete subtitle payload")
        mime = request.headers.get("content-type", "").split(";")[0]
        try:
            meta = await run_in_threadpool(probe, folder / "video", mime)
            content_hash = digest.hexdigest()
            video_id = config_id(content_hash, bytes(transcript), x_language)
            if transcript:
                (folder / "transcript").write_bytes(transcript)
                await run_in_threadpool(subtitles, folder / "transcript", video_id, meta.duration)
        except (ValueError, OSError, IndexError) as exc:
            raise HTTPException(422, str(exc)[:180]) from exc
        if row := load_row(video_id):
            return video_from(row)
        with database() as conn:
            folder.rename(ROOT / video_id)
            conn.execute(
                "INSERT INTO videos VALUES (?,?,?,?,?,'queued',?,NULL,NULL)",
                (
                    video_id,
                    content_hash,
                    unquote(x_video_name)[:180],
                    meta.model_dump_json(),
                    x_language,
                    time.time(),
                ),
            )
        return video_from(require(video_id))
    finally:
        if folder:
            shutil.rmtree(folder, ignore_errors=True)
        SPOOL.release()


@app.get("/videos/{video_id}")
def get_video(video_id: str) -> Video:
    return video_from(require(video_id))


@app.post("/videos/{video_id}/cancel")
def cancel(video_id: str) -> Video:
    require(video_id)
    with database() as conn:
        conn.execute(
            """UPDATE videos SET status=CASE status
          WHEN 'queued' THEN 'cancelled' ELSE 'cancelling' END
          WHERE id=? AND status IN ('queued','processing')""",
            (video_id,),
        )
    return get_video(video_id)


@app.post("/videos/{video_id}/retry")
def retry(video_id: str) -> Video:
    require(video_id)
    if not SPOOL.acquire(blocking=False):
        raise HTTPException(429, "Storage allocation is busy")
    try:
        with database() as conn:
            pending = conn.execute("SELECT count(*) FROM videos WHERE status IN (?,?,?)", ACTIVE).fetchone()[
                0
            ]
            if min(shutil.disk_usage(ROOT).free, MAX_DISK - disk_usage()) < ARTIFACT_RESERVE * (pending + 1):
                raise HTTPException(507, "Insufficient processing storage budget")
            conn.execute(
                "UPDATE videos SET status='queued',error=NULL WHERE id=? AND status IN ('failed','cancelled')",
                (video_id,),
            )
    finally:
        SPOOL.release()
    return get_video(video_id)


@app.get("/videos/{video_id}/media")
def media(video_id: str):
    kind = get_video(video_id).metadata.container
    mime = {"mov": "video/mp4", "matroska": "video/webm", "avi": "video/x-msvideo"}[kind]
    return FileResponse(ROOT / video_id / "video", media_type=mime)


@app.get("/videos/{video_id}/report")
def get_report(video_id: str) -> Report:
    return ready(video_id)[0]


@app.get("/videos/{video_id}/export")
def export(video_id: str):
    return Response(
        get_report(video_id).model_dump_json(),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="videoiq-report.json"'},
    )


@app.get("/videos/{video_id}/frames/{evidence_id}")
def get_frame(video_id: str, evidence_id: str):
    report, _ = ready(video_id)
    item = next((item for item in report.evidence if item.id == evidence_id and item.frame), None)
    if item is None:
        raise HTTPException(404, "Frame not found")
    return FileResponse(ROOT / video_id / str(item.frame), media_type="image/jpeg")


@app.post("/videos/{video_id}/answer")
def answer(video_id: str, body: Question) -> Answer:
    report, index = ready(video_id)
    result = validate_answer(report, index.ask(body.question))
    with database() as conn:
        conn.execute(
            """INSERT INTO answers SELECT ?,?,?,?
          WHERE EXISTS (SELECT 1 FROM videos WHERE id=? AND status='ready')""",
            (video_id, time.time(), body.question, result.model_dump_json(), video_id),
        )
        conn.execute(
            """DELETE FROM answers WHERE video_id=? AND rowid NOT IN
          (SELECT rowid FROM answers WHERE video_id=? ORDER BY rowid DESC LIMIT 50)""",
            (video_id, video_id),
        )
    return result


@app.delete("/videos/{video_id}", status_code=204)
def delete(video_id: str):
    folder = ROOT / video_id
    pending = ROOT / f"trash-{video_id}"
    staged = False
    try:
        with database() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT status FROM videos WHERE id=?", (video_id,)).fetchone()
            if row is None:
                raise HTTPException(404, "Video not found")
            if row["status"] in ACTIVE:
                raise HTTPException(409, "Cancel processing before deleting")
            if folder.is_dir():
                folder.rename(pending)
                staged = True
            conn.execute("DELETE FROM answers WHERE video_id=?", (video_id,))
            conn.execute("DELETE FROM videos WHERE id=?", (video_id,))
    except BaseException:
        if staged and load_row(video_id) is not None:
            pending.rename(folder)
        raise
    if staged:
        shutil.rmtree(pending, ignore_errors=True)
    indexes.cache_clear()
    return Response(status_code=204)
