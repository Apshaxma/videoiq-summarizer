# Known limitations

- Model-free language output is extractive. It returns excerpts and ranked
  candidates with deterministic citations. Factual completeness depends on
  sampled evidence and lexical recall.
- RGB histogram cuts favor abrupt appearance changes. Cuts during similar scenes,
  gradual transitions and brief events between samples can escape detection.
- OCR is English and sparse. Keyframe budgets can leave later portions unsampled.
- Chapter segmentation uses positional and lexical heuristics. The current short
  corpus does not validate semantic topic boundaries.
- Source playback depends on browser codec support. Seeking correctness beyond the
  verified Chromium and MP4 path needs additional evidence.
- Non-English speech, natural speech accuracy, speaker identity, complex layouts,
  true visual reasoning, live deployment and multi-user operation are unverified.
- Jobs have lifecycle states and a deadline. Progress is status-level rather than
  frame- or model-percent completion. A crash can leave durable scratch data until
  retry or cleanup. Parent termination via SIGKILL is outside cooperative shutdown.

The independent challenge exposed missed low-change scene cuts, lexical false
positives for unanswerable prompts, narrow visual query routing and weak
coverage of mixed-modality questions. The five-way ablation is synthetic and
does not validate natural video, semantic visual understanding or answer accuracy.

## Release boundary

All evaluated corpora were synthetic and natural-media generalisation remains
unverified. CLIP offers exploratory candidate frames. Appearance-answer
correctness, production authentication, and internet-facing operation are
unverified. FFmpeg, Tesseract and bundled native libraries retain residual
parser exposure, including validation-time parsing. Host/container resource
controls are necessary to bound system-wide memory or disk use.
