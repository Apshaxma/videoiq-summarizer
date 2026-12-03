![VideoIQ — multimodal video intelligence](docs/media/banner.svg)

VideoIQ turns a local video into a searchable evidence timeline. Inspect actual
frames, read on-screen text, skim timestamped excerpts, and seek to the evidence
behind a result. Built as part of [Ashutosh Sharma’s portfolio](https://github.com/Apshaxma).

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

The submitted synthetic benchmark used seven held-out two-frame videos and
imported subtitles. It combined CLIP with temporal expansion. The fresh
24-question synthetic challenge separated those contributions. Complete
evidence recovery was 3/20 with transcript, 10/20 with OCR added, 14/20
with OCR and temporal expansion, 15/20 with OCR and CLIP, and 19/20 with
all three. Production returns evidence excerpts and exploratory frames.
Three of four unanswerable fresh prompts returned loosely related text.
The original speech benchmark covered 13 reference words. Natural-media
generalisation and hosted deployment remain unverified.

See the [independent audit](docs/INDEPENDENT_AUDIT.md) and
[five-way ablation](docs/EVALUATION_REPORT.md#independent-reproduction-and-fresh-challenge).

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
videoiq.api:app`. See the [model card](docs/MODEL_CARD.md) for checksums and inference settings.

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

FFmpeg and PyAV parse local files. Default use is supervised by one trusted operator
over loopback. VideoIQ ships no hosted model integration. See the
[security boundary](docs/SECURITY_REVIEW.md) and [retention details](docs/PRIVACY_REVIEW.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md), [video processing](docs/VIDEO_PROCESSING.md),
  [temporal alignment](docs/TEMPORAL_ALIGNMENT.md), and [retrieval](docs/MULTIMODAL_RETRIEVAL.md)
- [Original audit](docs/INITIAL_AUDIT.md), [upgrade plan](docs/UPGRADE_PLAN.md), and [final audit](docs/FINAL_AUDIT.md)
- [Dataset card](docs/DATASET_CARD.md), [evaluation](docs/EVALUATION_REPORT.md),
  and [known limitations](docs/KNOWN_LIMITATIONS.md)
- [Demo guide](docs/DEMO_GUIDE.md), [learning guide](docs/LEARNING_GUIDE.md), and
  [interview preparation](docs/INTERVIEW_PREPARATION.md)

Codex contributed implementation, fixtures, and evaluation. See the
[AI assistance disclosure](docs/AI_ASSISTANCE.md).
