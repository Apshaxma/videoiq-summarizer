# Architecture

```mermaid
flowchart LR
    Upload --> Spool[Bounded upload + FFprobe]
    Spool --> DB[SQLite library and jobs]
    DB --> Worker[Supervised local process]
    Worker --> PTS[PyAV frame PTS and RGB histograms]
    Worker --> Audio[FFmpeg PCM and optional Whisper]
    PTS --> OCR[Tesseract OCR]
    PTS --> CLIP[Optional CLIP projections]
    PTS --> Evidence
    OCR --> Evidence[Validated evidence report]
    Audio --> Evidence
    Evidence --> Search[Per-video lexical indexes]
    CLIP --> Search
    Search --> UI[Excerpts and seekable citations]
```

`api.py` limits and streams request bodies to random staging directories.
`store.py` records jobs and runs one killable process group at a time.
`pipeline.py` extracts evidence and `schema.py` verifies the report. SQLite holds
typed JSON and Q&A results. Local files hold immutable uploads, frames and optional
projection matrices. FastAPI serves reports, media ranges, images and direct JSON exports.

Job state transitions are queued → processing → ready or failed. Active jobs may
pass through cancelling before being marked cancelled. An explicit retry requeues
a failed or cancelled import. Startup requeues interrupted jobs and uses an advisory
lock to prevent concurrent service owners of one storage directory. Model environment
and limit changes affect new imports through the processing identity. Configuration
changes do not rewrite prior reports. Model snapshots should be immutable.

HTTP API discovery is available at `/docs`. The report groups shots, chapters,
frames, OCR and speech for coherent navigation. Browser clients use native video
controls and set `currentTime` from verified report records. Keep one Uvicorn process.
