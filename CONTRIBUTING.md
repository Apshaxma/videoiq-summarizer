# Contributing

Use Python 3.12 and the committed uv lock. Install FFmpeg, Tesseract English, and
DejaVu Sans for generated media. Run Ruff, Mypy, and pytest using the commands
in AGENTS.md. The manual browser check uses a local Uvicorn server, Chromium
from Playwright, and the generated fixture. See the evaluation report for
model dependencies and commands.

Describe changes to timing, frame selection and retrieval in terms of measured behavior.
Keep generated media, private evidence and model binaries outside Git.
