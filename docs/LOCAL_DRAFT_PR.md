# Draft PR — Prepare VideoIQ for a source-only portfolio release

Base `c3f26a1da091b591f90c6ac2e5bf2a44a77f48b5`. Head branch
`codex/release-preparation`. This draft is local.

## Summary

- Refresh compatible Bookworm packages and cap individual FFmpeg/FFprobe
  allocations at 256 MiB.
- Document loopback binding, constrained container execution, separate native
  and Python advisory checks, and outstanding deployment limitations.
- Inventory publication rights and accessible deployment settings.
- Preserve the 68/100 and 75/100 audit scores, frozen scientific results,
  transcript plus OCR default, and exploratory CLIP.

## Verification

- Frozen Python 3.12 installation and 27 automated tests with real CLIP smoke
  inference, plus coverage, Ruff and Mypy.
- Docker package inventory and non-root, network-disabled OCR/range smoke test.
- Chromium desktop and mobile upload, evidence, seek and playback checks.
- Redacted Git-history secret scan and advisory review.

## Merge and publication boundary

Hold until the owner confirms rights, verifies inaccessible external app
integrations, and explicitly approves the push. This is a source-only review.
Public media processing and distribution of prebuilt images, generated media
and model binaries remain outside this release.
