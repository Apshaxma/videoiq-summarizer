# Working on VideoIQ

Keep processing local by default. Run `uv sync --locked`, `uv run ruff check .`,
`uv run mypy videoiq`, and `uv run pytest` before review. The local worker requires
Linux, FFmpeg/FFprobe and Tesseract for OCR. Keep uploaded media, runtime databases
and model snapshots out of Git. Evaluate changes on complete held-out videos.
Use the output schemas and actual presentation timestamps for any new citation.
Publishing changes, licensing, deployment and integration changes require owner approval.
