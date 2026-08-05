"""VideoIQ Summarizer — Streamlit app.

Upload a long video, get a structured summary with timestamped highlights,
then ask grounded questions about the content.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import streamlit as st

from rag import ask_question, build_chunks
from summarizer import summarize_transcript
from transcription import segments_to_text, transcribe_video

st.set_page_config(page_title="VideoIQ Summarizer", page_icon="🎬", layout="wide")

st.title("🎬 VideoIQ Summarizer")
st.caption("Long videos → structured summaries, timestamped takeaways & grounded Q&A.")

with st.sidebar:
    st.header("Configuration")
    key = st.text_input(
        "Google Gemini API key",
        type="password",
        help="Optional — falls back to the GEMINI_API_KEY environment variable.",
    )
    if key:
        os.environ["GEMINI_API_KEY"] = key

    st.info(
        "Tip: upload a talk, lecture or long demo. Whisper transcribes, "
        "Gemini distills, and retrieval keeps answers grounded."
    )

uploaded = st.file_uploader(
    "Upload a video", type=["mp4", "mov", "mkv", "webm", "avi"]
)

if uploaded is not None:
    with tempfile.NamedTemporaryFile(
        suffix=Path(uploaded.name).suffix, delete=False
    ) as tmp:
        tmp.write(uploaded.getvalue())
        video_path = tmp.name

    if st.button("🎧 Summarize", type="primary", use_container_width=True):
        try:
            with st.status("Processing…", expanded=True) as status:
                st.write("🎧 Extracting audio & transcribing…")
                segments = transcribe_video(video_path)
                transcript = segments_to_text(segments)
                st.write(f"✓ {len(segments)} segments · {len(transcript):,} chars")

                st.write("🧠 Distilling a structured summary…")
                summary = summarize_transcript(transcript)
                status.update(label="Done!", state="complete")

            st.session_state["summary"] = summary
            st.session_state["chunks"] = build_chunks(segments)
        except Exception as exc:  # noqa: BLE001 — surface errors in the UI
            st.error(f"Something went wrong: {exc}")
        finally:
            Path(video_path).unlink(missing_ok=True)

if "summary" in st.session_state:
    summary = st.session_state["summary"]

    st.subheader(f"📝 {summary.get('title', 'Summary')}")
    st.write(summary.get("summary", ""))

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Key points**")
        for point in summary.get("key_points", []):
            st.markdown(f"- {point}")
    with col_b:
        st.markdown("**⏱ Highlights**")
        for hl in summary.get("highlights", []):
            st.markdown(f"- **`{hl.get('time')}`** — {hl.get('text')}")

    st.divider()
    st.subheader("💬 Ask about the video")
    question = st.text_input(
        "Question", placeholder="e.g. What were the three main arguments?"
    )
    if st.button("Answer", type="primary") and question:
        with st.spinner("Searching the transcript…"):
            st.markdown(ask_question(st.session_state["chunks"], question))

st.markdown("---")
st.caption(
    "Built with Whisper · Gemini · FAISS-style retrieval · Streamlit — "
    "see the repo README for setup."
)
