# Project case study

VideoIQ started as a transcript summarizer with an incompatible keyword fallback.
The upgraded pipeline aligns actual decoded video timestamps with subtitle or ASR
intervals and OCR points. Typed evidence now serves retrieval, summaries and seekable
citations from the same source of truth. OCR improved evidence recovery for
written slide content in the generated test set. CLIP extends candidate-frame
retrieval while leaving appearance interpretation to the operator.

The engineering choice was to make a local, inspectable pipeline with small
artifacts, explicit resource budgets and deterministic evidence. It trades high
throughput and rich reasoning for independently inspectable playback and scoring.
See EVALUATION_REPORT.md for denominators and failures.
