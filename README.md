![VideoIQ — multimodal video intelligence](docs/media/banner.svg)

VideoIQ is a supervised local prototype for multimodal video evidence retrieval
and extractive summarisation. Inspect sampled frames, search timestamp-aligned
speech and OCR excerpts, and seek to the cited point in playback.
Part of [Ashutosh Sharma’s portfolio](https://github.com/Apshaxma).

![VideoIQ running in Chromium with an OCR citation and its source frame](docs/media/workspace.png)

[Mobile workspace capture](docs/media/mobile.png).

## What it measures

| Retrieval configuration | All required evidence in top 5 | Required targets recovered | MRR@5 |
|---|---:|---:|---:|
| Transcript only | 6/40 | 12/53 | 0.300 |
| Transcript + OCR | 26/40 | 39/53 | 0.825 |
| Transcript + OCR + experimental CLIP and temporal expansion | 40/40 | 53/53 | 0.763 |

Seven generated test videos contain only two main visual shots each. A top-five
candidate budget can include both frames. The CLIP result combines rank fusion
and temporal expansion, and visual appearance answers remain manual inspection
tasks. See [evaluation methods and costs](docs/EVALUATION_REPORT.md).

## Independent audit

The separate engineering audit used the same AI-assisted implementation workflow
without independent human adjudication. It scored the submitted candidate 68/100
and the repaired candidate 75/100. All evaluated video corpora were synthetic.
Natural-media generalisation remains unverified.

| Fresh challenge configuration | Complete tasks | Targets recovered | Evidence precision |
|---|---:|---:|---:|
| A · Transcript | 3/20 | 5/27 | 55.6% |
| B · Transcript + OCR | 10/20 | 17/27 | 70.8% |
| C · B + temporal expansion | 14/20 | 21/27 | 75.0% |
| D · B + CLIP | 15/20 | 22/27 | 23.2% |
| E · B + CLIP + temporal expansion | 19/20 | 26/27 | 27.4% |

Transcript plus OCR remains the default. CLIP retrieves exploratory candidate
frames. Verified visual reasoning and appearance-answer correctness remain
unestablished. Fresh extractive answers recovered complete required evidence on
13/20 tasks and appropriately abstained on 1/4 unanswerable tasks. All 32
citations resolved, and 20 matched required targets. Summary highlights
covered 12/32 distinct authored text units.

The histogram detector missed all 24 similar-background cuts. Periodic sampling
covered all 28 annotated intervals. OCR scoring used controlled text panels.
The original speech evaluation involved 13 reference words. Whisper segment
starts were consistently early on the tested synthetic clips, while the
extracted audio preserved the measured onset. No fixed correction was applied.

On the audit machine, the rerun took 10.46 s median per short clip and 15.01 ms
median ranking. The 180 s stress run took 147.82 s and retained 30 frames,
with 497 MiB cumulative peak RSS. Concurrent verification affected timings.
[Full audit](docs/INDEPENDENT_AUDIT.md) · [Evaluation report](docs/EVALUATION_REPORT.md).

## Run the credential-free demo

On Linux with Python 3.12, uv, FFmpeg, FFprobe, Tesseract English and DejaVu Sans Bold:

```bash
uv sync --locked --python 3.12
uv run --locked python -m evaluation.fixtures
uv run --locked uvicorn videoiq.api:app --host 127.0.0.1 --port 8000
```

Open [the local workspace](http://127.0.0.1:8000). Upload
`evaluation/generated/orbital/video` as the video and
`evaluation/generated/orbital/transcript` as the optional transcript. The fixture
files have extensionless storage names. Copy them to `orbital.mp4` and
`orbital.srt` if your file picker filters by extension. Ask about *orbital
stabilizers* for transcript evidence and *NIGHT text on the slide* for OCR evidence.
Set `VIDEOIQ_SYNTHETIC_SPEECH=1` during fixture generation to add eSpeak NG speech.

```bash
docker build -t videoiq .
docker run --rm --cap-drop ALL --security-opt no-new-privileges \
  --memory=2g --memory-swap=2g --cpus=2 --pids-limit=128 \
  --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  -p 127.0.0.1:8000:8000 -v videoiq-data:/data videoiq
```

## Optional CPU models

Use local, immutable snapshots. The default container and demo use imported
captions when supplied, and require zero model downloads for OCR and playback.

```bash
uv sync --locked --extra speech --extra visual
uv run --locked --extra speech --extra visual hf download Systran/faster-whisper-base.en \
  config.json model.bin tokenizer.json vocabulary.txt \
  --revision 3d3d5dee26484f91867d81cb899cfcf72b96be6c
uv run --locked --extra speech --extra visual hf download Xenova/clip-vit-base-patch32 \
  tokenizer.json onnx/vision_model_quantized.onnx onnx/text_model_quantized.onnx \
  --revision 07f731b0c5a8788359c7d34d35f248f341159dbb
```

Set `VIDEOIQ_WHISPER_PATH` and/or `VIDEOIQ_CLIP_PATH` to the desired snapshot
directory, and launch via `uv run --locked --extra speech --extra visual uvicorn
videoiq.api:app --host 127.0.0.1`. See the [model card](docs/MODEL_CARD.md) for checksums and inference settings.

## How evidence flows

```text
Upload → signature and stream validation → supervised SQLite job
  ├─ Audio → 16 kHz PCM → optional Whisper → speech intervals
  └─ Video → decoded PTS → shots and frames → OCR points / CLIP projections
                     ↓
     Typed evidence → per-video retrieval → literal citation → player seek
```

An evidence record stores a video ID, stable evidence ID, modality, time interval
or point, provider, and the original excerpt or frame reference. The report checks
citations against the source record. A citation’s correctness as a database
reference and its support for an answer are scored separately.

Use the application on loopback with trusted media. The container listens on its
internal interface so Docker can forward the host loopback port. Native parser
advisories remain open, process isolation is limited, and authentication and
public production security are unverified. The Docker example applies
container-wide resource controls. [Security review](docs/SECURITY_REVIEW.md) ·
[Native dependencies](docs/NATIVE_DEPENDENCY_SECURITY.md) ·
[Privacy](docs/PRIVACY_REVIEW.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md), [video processing](docs/VIDEO_PROCESSING.md),
  [temporal alignment](docs/TEMPORAL_ALIGNMENT.md), and [retrieval](docs/MULTIMODAL_RETRIEVAL.md)
- [Original audit](docs/INITIAL_AUDIT.md), [upgrade plan](docs/UPGRADE_PLAN.md), and [final audit](docs/FINAL_AUDIT.md)
- [Dataset card](docs/DATASET_CARD.md), [evaluation](docs/EVALUATION_REPORT.md),
  and [known limitations](docs/KNOWN_LIMITATIONS.md)
- [Release readiness](docs/RELEASE_READINESS.md) and [publication rights](docs/PUBLICATION_RIGHTS.md)
- [Demo guide](docs/DEMO_GUIDE.md), [learning guide](docs/LEARNING_GUIDE.md), and
  [interview preparation](docs/INTERVIEW_PREPARATION.md)

Codex contributed implementation, fixtures, and evaluation. See the
[AI assistance disclosure](docs/AI_ASSISTANCE.md).
