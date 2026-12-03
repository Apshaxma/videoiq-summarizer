# Draft PR — Independent evaluation and bounded reliability fixes

Base commit `175704fde1b2913cb62a2656e250c4cc8089ee4e`. Head branch
`codex/independent-audit`. This draft is local.

## Summary

- Preserve and reproduce the original benchmark. Add a frozen four-video
  synthetic challenge and separate OCR, CLIP and temporal expansion.
- Recover interrupted media deletion using SQLite state. Restrict MOV
  references, recheck decoded frame dimensions and keep temporal results in
  the requested modality. Label exploratory visual frames explicitly.
- Clarify evidence retrieval, extractive answer, alignment and release limits.

## Validation

- Locked Python 3.12 installation, Ruff, Mypy and 27 tests with actual CLIP.
- Independent original benchmark reproduction and submitted/repaired
  challenge reruns.
- Non-root offline Docker smoke checks for OCR and HTTP 206.
- Chromium upload, speech/OCR citations, seek and mobile workstation checks.

## Review

Inspect native parser advisories, persistence changes and challenge labels.
Keep public distribution pending owner rights review, parser containment,
authentication and stronger evidence of performance outside synthetic fixtures.
