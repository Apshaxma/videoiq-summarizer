# Final engineering audit

Evidence reviewed after implementation included the original Git tree, locked
runtime, final fixture benchmark, API and browser checks, container smoke test
and source diff. This is a separate self-audit by the implementation agent.
An independent human review has not occurred.

| Rubric | Original | Upgrade | Basis and deductions |
|---|---:|---:|---|
| Core functionality | 5/15 | 12/15 | Genuine frame decoding, OCR, local inference interfaces, typed evidence, QA, UI seeking. Visual interpretation and richer summaries are absent. |
| Architecture and code quality | 5/15 | 12/15 | Modular API, data, pipeline and ranking with killable jobs. Per-job model startup and stage-level visibility remain constraints. |
| Technical depth and originality | 3/15 | 12/15 | Actual PTS, multimodal corpus, CLIP projections and deterministic citation checks. Simple scene/chapter heuristics. |
| Testing and reliability | 1/15 | 11/15 | Integration, native media, browser, model and failure tests. Native parser coverage, unusual timing and recovery durability are incomplete. |
| Evaluation and reproducibility | 0/10 | 7/10 | Frozen whole-video split and executable comparison with honest denominators. Synthetic template overlap and small per-video candidate sets. |
| Security and privacy | 2/10 | 7/10 | Local-only workflows, subprocess and upload restrictions, scope checks, non-root image. Native parsing risk, no auth, no independent dependency audit. |
| Documentation | 4/10 | 8/10 | README, walkthrough, experiment, attribution, security boundaries and mentoring. Natural-media case study unavailable. |
| Deployment and CI/CD | 0/5 | 3/5 | Reproducible Python dependencies, Docker runtime verification and a verification workflow. Hosted CI and automatic deployment remain untested. |
| User experience | 2/5 | 4/5 | Working playback, cite-to-seek, library, evidence tabs, mobile behavior. No percentage progress or playback conversion. |
| **Total** | **22/100** | **76/100** | Release recommendation is supervised local demonstration. |

The original had no declared software license, tracked deployment configuration,
or native artifacts. The upgrade includes only original media generator assets and
local benchmark screenshots. No repository change was published. External deployment
integrations remain unverified. See SECURITY_REVIEW.md and RELEASE_READINESS.md
before distributing the service outside loopback.

Final verification included 25 passing automated tests with the optional real
CLIP test enabled and 89% statement coverage, plus lint, type checking, Chromium
upload, real seek and a narrow viewport test. The non-root container independently
recognized both silent fixture slides and returned HTTP 206 for a source range.
Whisper decoded three generated English clips with 3/13 word edits. ASR segment
starts were 1.2 seconds early on this setup. The public GitHub deployment query
returned zero visible deployments. Remote repository settings may expose private
integrations to the owner.

The separate dependency check found and remediated Pillow advisories by
updating the lock. The follow-up advisory check reported no findings for
the Python runtime lock, including optional extras. Native and container OS
package auditing is still pending.
