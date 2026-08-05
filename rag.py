"""Chunked transcript retrieval (RAG) + grounded Q&A."""

from __future__ import annotations

import os
import re

import numpy as np
import google.generativeai as genai

MODEL_NAME = os.environ.get("VIDEOIQ_MODEL", "gemini-1.5-flash")
CHUNK_CHARS = 1500
OVERLAP_CHARS = 200


def build_chunks(segments: list[dict]) -> list[str]:
    """Merge transcript segments into overlapping text chunks."""
    text = "\n".join(f"[{_fmt(s['start'])}] {s['text']}" for s in segments)
    chunks, current = [], ""
    for part in re.split(r"(?<=[.!?])\s+", text):
        if len(current) + len(part) > CHUNK_CHARS and current:
            chunks.append(current)
            current = current[-OVERLAP_CHARS:] + " " + part
        else:
            current = f"{current} {part}".strip()
    if current:
        chunks.append(current)
    return chunks or [text]


def embed(texts: list[str]) -> np.ndarray:
    """Embed texts with Gemini embeddings; falls back to TF-IDF vectors."""
    key = os.environ.get("GEMINI_API_KEY", "")
    if key:
        try:
            genai.configure(api_key=key)
            result = genai.embed_content(
                model="models/text-embedding-004", content=texts
            )
            return np.array(result["embedding"])
        except Exception:
            pass
    # Keyword fallback so the pipeline still runs without API access.
    return _tfidf(texts)


def _tfidf(texts: list[str]) -> np.ndarray:
    from sklearn.feature_extraction.text import TfidfVectorizer

    vec = TfidfVectorizer(stop_words="english", max_features=5000)
    return vec.fit_transform(texts).toarray().astype(np.float32)


def _cosine(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-9)
    b = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-9)
    return a @ b.T


def ask_question(chunks: list[str], question: str, top_k: int = 3) -> str:
    """Return a grounded answer using the most relevant chunks."""
    chunk_vecs = embed(chunks)
    q_vec = embed([question])
    scores = _cosine(chunk_vecs, q_vec).ravel()
    idx = np.argsort(scores)[::-1][:top_k]

    context = "\n\n".join(
        f"--- chunk {i + 1} (relevance {scores[i]:.2f}) ---\n{chunks[i]}" for i in idx
    )

    key = os.environ.get("GEMINI_API_KEY", "")
    if key:
        genai.configure(api_key=key)
        model = genai.GenerativeModel(MODEL_NAME)
        resp = model.generate_content(
            "Answer strictly from the transcript chunks below. If the answer "
            "isn't in the chunks, say so.\n\n"
            f"QUESTION: {question}\n\n{context}"
        )
        return resp.text.strip()

    return (
        f"Keyword fallback (no Gemini key): most relevant excerpts —\n\n{context}"
    )


def _fmt(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"
