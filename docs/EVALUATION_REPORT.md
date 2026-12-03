# Evaluation report

One development video and seven final videos are split by complete source. The
shared scene layout was authored together, so this is a bounded synthetic evaluation.
There are 54 final questions, including 40 with required evidence and 14 unanswerable
questions. Correct evidence matches the source modality and time interval without
referencing implementation IDs. All runs use the same gold tasks and top-five
budget. Configuration C also uses the temporal expansion described below.

| Final category | Questions | A transcript | B transcript + OCR | C B + CLIP and temporal expansion |
|---|---:|---:|---:|---:|
| Speech | 6 | 6 | 6 | 6 |
| OCR | 14 | 0 | 14 | 14 |
| Both speech and OCR | 6 | 0 | 6 | 6 |
| Temporal | 7 | 0 | 0 | 7 |
| Visual frame | 7 | 0 | 0 | 7 |
| Full required evidence | 40 | 6 | 26 | 40 |
| Individual required targets | 53 | 12 | 39 | 53 |
| MRR@5 | 40 | 0.300 | 0.825 | 0.763 |
| Empty results for unanswerables | 14 | 14 | 14 | 0 |

In B, plain top-five retrieval locates the first OCR anchor and misses the
second target on the temporal questions. C adds bounded forward OCR neighbors
within 8 s after ranking for temporal questions. The C temporal uplift is a
combined-system result. The separate answer heuristic also uses temporal
expansion. Each final video offers two frames and CLIP can return both within
the retrieval budget. The visual figure validates index/retrieval plumbing,
with little power to discriminate good ranking. C lowers MRR and returns
frame distractors for all unanswerable questions. Default mode remains speech
and OCR.

Tesseract exactly recovered 204/204 reference characters and 35/35 words
after case folding, for 14 large, high-contrast headings. Detected hard-cut
precision and recall were both 7/7 within 0.5 s, with 0 s mean error on these
matches. The 14 saved frames covered 14/14 target intervals with zero exact
duplicate hashes. Controlled automated probes include VFR, audio offset,
video timeline offset, silence and range playback. Chapter segmentation
accuracy and graded per-citation semantic support require separate gold data.

Extractive Q&A returned all required evidence in 33/40 cases, abstained on
14/14 unanswerable cases, and returned candidate frames for seven appearance
questions. This measures evidence-backed completion, with appearance correctness
unscored. All 66 citations resolved exactly and 53 matched a predefined required
target. The other citations may give context. Extractive summaries reproduced
20/20 prescribed source excerpts exactly and covered 20/20 target points on the
simple fixtures. No natural-media factual correctness, free-form claim-support,
human-adjudicated QA accuracy or unsupported claim rate is inferred.

## Run

```bash
VIDEOIQ_SYNTHETIC_SPEECH=1 uv run --locked python -m evaluation.fixtures
uv run --locked --extra speech --extra visual python -m evaluation.run
uv run --locked --extra speech --extra visual python -m evaluation.operations
```

Install eSpeak NG for the generated spoken variants. Set the pinned model snapshot
paths before benchmarking C or ASR. Run with Tesseract English installed. Outputs
are the dashboard JSON and operations-results JSON. With CLIP disabled, the
script produces the A/B comparison.

## Performance

The mixed A/B/C run was recorded on an Intel Core i7-5600U with four logical
CPUs and approximately 15 GiB RAM. It used 960×540 twelve-second clips plus the
separate stress workload. Median combined processing was 7.27 s per clip
(about 36.3 s per video minute), including 2.44 s frame extraction, 3.56 s OCR,
and 1.37 s embedding time. Median in-process rank latency across all three
configurations was 12.0 ms, and text/index construction median was 25.8 ms.
Concurrent verification jobs were running during measurement. The process high
water mark was 397 MiB RSS. Largest per-fixture directory was 285 KiB including
source files, two JPEGs and CLIP vectors. The two-frame projection payload is
4 KiB plus its NumPy header. Largest report JSON was 3.8 KiB.

## English speech and stress run

The pinned Whisper checkpoint was evaluated on three original eSpeak clips
(36 s of source video and 13 reference words). It returned a transcript for
all three. After case folding and stripping periods, it made three word
edits (WER 23.1%). All errors occurred in the aquifer clip. Measured per-clip
decoding took 7.08–8.67 s, a median real-time factor of 0.626 on the 12 s
containers. Model load in the warm-run process took 1.36 s and PCM extraction
took 0.18–0.29 s per clip. Each predicted interval started at 0 s even though
fixture audio was padded by 1.2 s. Isolated correct words may therefore have
early citations. There was no human speech in this ASR check. The retrieval
comparison used imported transcripts to isolate retrieval from recognition.

The 180 s looping stress video took 118.89 s end to end (39.6 s per video
minute), including 29.77 s frame extraction, 71.28 s OCR and 17.84 s vision
embedding. It retained 30 keyframes. Peak process RSS across the ASR and
stress stages was 505 MiB. Scratch and artifacts together occupied 1.39 MiB
and the serialized report occupied 40.9 KiB. These measurements are cumulative
and do not isolate child-process peaks for Tesseract or FFmpeg.

The measured benchmark and stress run used Pillow 12.3.0. The release lock
was subsequently updated to Pillow 13.0.0 following dependency review.
Rerun the scripts against the locked environment to measure timings on that
specific build.
