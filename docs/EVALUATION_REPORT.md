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

## Independent reproduction and fresh challenge

The submitted commit reproduced 6/40, 26/40 and 40/40 fully recovered tasks,
12/53, 39/53 and 53/53 targets, and MRR@5 0.300, 0.825 and 0.7625.
The stored original regression suite is unchanged. It excluded Orbital from
scoring. Shared two-slide design, repeated question templates, first-slide
wording, near-identical stationary layouts and exact imported subtitle labels
limit independence. Evidence IDs are hashes and were not exposed to question
construction. The original scorer can reuse one record across overlapping
targets because it uses independent any-matches. The original targets in the
54 questions are disjoint by modality or time, so repeated assignment did not
inflate those reported counts. Expansion truncates to five, but can be starved
when the initial list fills the budget. MRR drops because added frames can
precede the first relevant evidence even when the relevant result remains in K.

The 33/40 answer-stage number measures required citations after intent routing.
Temporal answers first find an anchor and then retrieve neighbors separately,
recovering the seven original temporal tasks omitted by plain B retrieval.
All 66 citations resolve, 53 match an annotated target, and 14/14 unanswerable
items abstain in that particular toy fixture. The 20 summary references measure
coverage of expected excerpts and cannot support a general factuality claim.

The fresh audit uses four 35-second original synthetic panel recordings with
seven indexed frames each, 24 questions, 20 answerable tasks and 27 distinct
targets. It contains repeated phrases and cards, values that disagree between
caption and OCR, shape distractors, a silent panel, compression, and text that
resembles a prompt injection. It has no natural footage or human gold. The
frozen scoring protocol and generator are in evaluation/challenge-protocol.md
and evaluation/challenge_media.py. Top K stays five and each result is matched
at most once per task.

| Configuration | Complete /20 | Targets /27 | MRR@5 | Evidence precision | Median ms | Irrelevant frames |
|---|---:|---:|---:|---:|---:|---:|
| A speech | 3 | 5 | .250 | 55.6% | 1.68 | 0 |
| B speech + OCR | 10 | 17 | .700 | 70.8% | 4.21 | 0 |
| C B + temporal | 14 | 21 | .700 | 75.0% | 4.22 | 0 |
| D B + CLIP | 15 | 22 | .688 | 23.2% | 78.37 | 79 |
| E D + temporal | 19 | 26 | .688 | 27.4% | 67.79 | 75 |

For A/B/C/D/E respectively, speech was 3/3 throughout, OCR 0/5 then 5/5
throughout, combined speech/OCR 0/3 then 2/3 throughout, temporal
0/4, 0/4, 4/4, 0/4, 4/4, and appearance frames 0/5, 0/5, 0/5,
5/5, 5/5. D and E return irrelevant frame candidates even for questions
without any gold evidence. These are nearest neighbors. The experiment did
not calibrate a similarity threshold, change the default or use visual matches
as support for text answers.

All 28 gold scene intervals had sampled frames and the normalized OCR outputs
had zero character edits across 364 gold characters. The cut detector missed
all 24 transitions among similar-background panels. There were zero detected
noninitial cuts, so precision is undefined and recall is zero. Sampling still
recovered the panels. No claims about handwriting, very small fonts or natural
footage are supported.

The fresh QA heuristic returned complete annotated evidence on 13/20 submitted
tasks. It supplied both conflicting values in the mixing query but omitted
evidence on two of three multimodal prompts. Only 1/4 unavailable answers
explicitly abstained. Three offered loosely related text, including quotes
about glycerol or sandpaper that cannot answer the supplier or brand question.
Five appearance requests abstained without frames because their shape
phrasing did not match the production visual routing heuristic. Frame retrieval
in the ablation remained available as a separately selected modality.
Answers use excerpts rather than synthesis. Incomplete and irrelevant
quotations demonstrate why citation integrity cannot measure answer quality.
Highlights reproduced 12/32 distinct authored text units. The short excerpts
were in timestamp order with zero normalized duplicate text in highlights,
but many details and qualifications were absent.

The fresh run used about 26.8–38.8 s per clip with concurrent verification.
The saved CLIP matrix added 14,464 bytes per video. Cumulative process RSS
reached 418 MiB with loading, decoding, OCR and models combined. It is not a
model-specific memory delta. The submitted regression rerun measured about
10.46 s median processing and 15.01 ms median ranking on the final
Pillow lock with concurrent test workload. Timings are descriptive.

The repaired rerun preserved all five complete recovery, target recovery and
MRR results. It also preserved 13/20 complete evidence responses and 1/4
known-unanswerable abstentions. All 32 returned citations resolved, and
20 matched distinct required targets. These unchanged totals support the
bounded nature of the repair. Citation validity and task relevance were
measured independently.

The independently rerun 180.000 s stress file retained 30 frames and consumed
1.39 MiB of scratch and artifact storage. Wall time was 147.82 s, including
73.89 s frame work, 58.79 s OCR, and 15.13 s CLIP. The cumulative high-water
RSS was 497 MiB. The exact prior 118.89 s and 505 MiB were not reproduced.
The same process timed cold Whisper load at 3.90 s and per-clip warm recognition
at 20.19–31.07 s with concurrent verification. The three ASR outputs
reproduced the prior 3/13 word edits and early segment starts. This is
a small, concurrently loaded benchmark and cannot establish stable
throughput or isolated per-model memory.

To run the challenge from a locked workspace with FFmpeg, Tesseract and
DejaVu Sans, first set VIDEOIQ_CLIP_PATH to the pinned snapshot, then run:

```bash
uv sync --locked --extra visual
uv run --locked --extra visual python -m evaluation.challenge_media
uv run --locked --extra visual python -m evaluation.challenge_run /tmp/videoiq-challenge.json
```

## Release preparation

The scientific results and 68/100 submitted and 75/100 repaired assessments
remain unchanged. The same AI-assisted workflow implemented and separately audited
the candidate, with no independent human adjudication. All corpora were synthetic,
and the credential-free example used imported subtitles. Natural-media
generalisation, appearance-answer correctness, and public production security
remain unverified. Whisper segment starts were early on the 13-word synthesized
speech check. Timelines preserve observed PCM onset without a constant offset
adjustment. Native media parser exposure and aggregate resource containment remain
release limitations. No model or benchmark tuning was performed in release prep.
