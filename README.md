# 🎬 VideoIQ Summarizer

Turn long videos into instant, structured summaries — with timestamped takeaways,
key quotes and grounded Q&A over the transcript.

Built as part of [Ashutosh Sharma's](https://github.com/Apshaxma) portfolio.

## What it does

1. **Transcribe** — extracts audio from an uploaded video and transcribes it with OpenAI Whisper.
2. **Distill** — condenses a long transcript into a structured brief: TL;DR, key points,
   and timestamped highlights with speaker-level quotes.
3. **Answer** — asks questions over the transcript using chunked retrieval (RAG),
   so every answer is grounded in the actual video content.

## Architecture

```
┌────────────┐   ┌──────────────────┐   ┌─────────────────┐   ┌───────────────┐
│  Streamlit │──▶│  transcription   │──▶│  summarizer     │──▶│  rag (FAISS)  │
│  UI        │   │  (Whisper)       │   │  (Gemini)       │   │  Q&A          │
└────────────┘   └──────────────────┘   └─────────────────┘   └───────────────┘
```

- **`app.py`** — Streamlit UI and orchestration.
- **`transcription.py`** — audio extraction (`ffmpeg`) + Whisper transcription.
- **`summarizer.py`** — Gemini-powered structured summaries and timestamped highlights.
- **`rag.py`** — transcript chunking, embedding, FAISS index and grounded Q&A.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# ffmpeg is required for audio extraction:
#   Ubuntu/Debian:  sudo apt install ffmpeg
#   macOS (Homebrew): brew install ffmpeg
#   Windows:        https://ffmpeg.org/download.html

export GEMINI_API_KEY="your-google-ai-studio-key"   # or paste it in the sidebar

streamlit run app.py
```

## Usage

1. Upload a video (`mp4`, `mov`, `mkv`, `webm`, `avi`).
2. Click **Summarize** — transcription + summary run in one pass.
3. Ask follow-up questions in the **Ask about the video** box for grounded answers.

## Notes

- First run downloads the Whisper model (default `base`).
- Summaries are generated with Google Gemini (`gemini-1.5-flash` by default — swap
  the model constant in `summarizer.py` for a larger model on long inputs).
- Chunked retrieval uses sentence embeddings for semantic search; a keyword
  (TF-IDF) fallback kicks in when embeddings are unavailable.

## Stack

Python · OpenAI Whisper · ffmpeg · Google Gemini · FAISS · scikit-learn · Streamlit
