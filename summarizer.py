"""Gemini-powered structured summarization for the VideoIQ Summarizer."""

from __future__ import annotations

import json
import os

import google.generativeai as genai

MODEL_NAME = os.environ.get("VIDEOIQ_MODEL", "gemini-1.5-flash")


def _client() -> genai.GenerativeModel:
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set")
    genai.configure(api_key=key)
    return genai.GenerativeModel(MODEL_NAME)


_PROMPT = """
You are a meticulous video summarizer. Given a timestamped transcript, produce a
strict JSON object with exactly this shape:

{
  "title": "suggested short title",
  "summary": "a concise 3-5 sentence TL;DR",
  "key_points": ["point 1", "point 2", ...],
  "highlights": [
    {"time": "MM:SS", "text": "short memorable quote or takeaway"}
  ]
}

Rules:
- highlights must reference real timestamps present in the transcript.
- Keep highlights under 3 per 15 minutes of content.
- Return ONLY valid JSON, no markdown fences.
"""


def summarize_transcript(transcript_text: str) -> dict:
    """Return a dict with title/summary/key_points/highlights."""
    model = _client()
    resp = model.generate_content(f"{_PROMPT}\n\nTRANSCRIPT:\n{transcript_text}")
    raw = resp.text.strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(raw)
