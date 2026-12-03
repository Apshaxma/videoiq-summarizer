# Independent engineering audit

Submitted commit `175704fde1b2913cb62a2656e250c4cc8089ee4e`, baseline
`791437a03fcd3ec5c2ec0e6509d23f01544aba46`. The same Codex assistant
implemented the prior release and conducted this separate evidence review.
There was no independent human adjudication. The evaluation manifest was frozen
in `7628799` before challenge runs and targeted repairs.

## Submission verification

Executing baseline rag.py with NumPy and scikit-learn reproduced mismatched
dimensions both with independent TF-IDF fits and with an injected Gemini
success/failure split. The Gemini boundary was a local stub. Source shows two
embedding calls on every question. Baseline app.py with a Streamlit double
left two temporary uploads after two reruns and continued exposing stale state.
The sidebar wrote credentials to process-wide environment state. Baseline
README claims FAISS and speaker-level quotes. Baseline implementation uses NumPy
ranking and Whisper transcript chunks and includes neither speaker attribution
nor visual analysis.

The candidate replaced these paths with per-video cached indexes, SQLite job
status, cleanup, and local-only model providers. Exact submitted project
installed into a clean Python 3.12 environment from the lock. Ruff and Mypy
passed. The submitted test suite passed 25 tests at 90% statement coverage
with actual CLIP inference enabled, compared with the prior rounded 89%.
The repaired suite passed 27 tests at 90%. The original benchmark metrics
reproduced exactly to reported precision. See EVALUATION_REPORT.md for
the statistical interpretation and fresh ablation.

## Targeted repairs

- Stage deletion by renaming its media directory before the SQLite transaction
  commits. On restart the database determines whether to restore or purge the
  staging directory. Test covers both states.
- Enforce dimension limits on decoded frames before RGB conversion. FFmpeg,
  FFprobe and PyAV explicitly disable MOV external data references and allow
  the file protocol for local inputs.
- Keep temporal follow-ups within the modality requested by the question.
  Visual frame candidates explicitly say an answer is unavailable.
- Retain the baseline default retrieval and shipped regression benchmark.
  Fresh results did not drive threshold or model tuning.

## Rubric

| Category | Submitted | Repaired | Evidence |
|---|---:|---:|---|
| Core functionality | 11/15 | 11/15 | Working local multimodal evidence paths and UI, weak appearance answer routing and abstention |
| Architecture and code quality | 11/15 | 12/15 | Clear local components, deletion recovery improved, process and cache boundaries remain |
| Technical depth and originality | 11/15 | 11/15 | PTS, OCR, CLIP and citation integrity, shot recall poor across similar cards |
| Testing and reliability | 10/15 | 11/15 | Reproduced native paths, deletion and modality regressions covered |
| Evaluation and reproducibility | 5/10 | 8/10 | Exact reproduction, frozen fresh ablation, synthetic limitations remain |
| Security and privacy | 5/10 | 6/10 | Narrower parser inputs, native advisories and absent hard worker memory limit |
| Documentation | 8/10 | 9/10 | Clear claims and updated audit with independently checkable findings |
| Deployment and CI/CD | 3/5 | 3/5 | Local container and hosted configuration only |
| User experience | 4/5 | 4/5 | Working seekable mobile workspace, heuristic answer limits |
| **Total** | **68/100** | **75/100** | Review for supervised local use only |

A clean candidate review establishes trusted-file local use. Missing owner
rights confirmation, known native package advisories, unverified authorization
boundaries and process memory isolation block public deployment. The challenge
establishes harness behavior and some transfer to novel synthetic layouts. It
does not establish natural-video or visual reasoning performance.

Both exact-candidate and repaired container builds completed and served
HTTP 206 as UID 10001. The locked Python advisory check reported no known
findings across 40 packages. The separate native tracker review found open
issues in the Docker package versions. The expected local UI flows and
Chromium evidence seeking were checked with real processed fixtures.

A second Chromium walkthrough exercised cancellation, retry, chapter seeking,
switching between two real videos without stale evidence, and file deletion
through the interface. Test proof of restart recovery uses prepared SQLite
fixtures and does not simulate every process power-loss timing. The unsupported
media error text and every possible failure path were not exercised in Chromium.
