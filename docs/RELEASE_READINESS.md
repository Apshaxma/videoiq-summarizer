# Release readiness

VideoIQ is a supervised, loopback-only prototype for multimodal video evidence
retrieval and extractive summarisation. The reviewed engineering score remains
75/100, with 68/100 for the submitted audit candidate. This bounded preparation
preserves the original results, default transcript plus OCR configuration and
exploratory CLIP capability. The separate audit used the same AI-assisted
implementation workflow and included no independent human adjudication.

## GitHub source publication

Hold pending owner confirmation of source, history, branding, screenshot, and
fixture rights and explicit push approval. Once cleared, a source-only portfolio
publication can document the security limits and trusted-media requirement.
Model weights, tokenizers, generated videos, and container images stay outside
the source release. [Rights inventory](PUBLICATION_RIGHTS.md).

## Public application deployment

Keep disabled. Native media advisory exposure remains and native libraries
parse some container and codec metadata before application validation. The app
assumes a trusted local operator and has no production authentication.
Docker resource controls reduce the impact of resource consumption without
establishing parser containment. [Native dependency review](NATIVE_DEPENDENCY_SECURITY.md).

## Deployment integration review

Read-only authenticated GitHub metadata on 4 December 2026 returned a public
repository on main, no reported license, no repository webhooks, deployments,
environments or Actions workflows on GitHub, with Pages disabled
and its endpoint returning 404. The local candidate has only a verification
workflow on pushes and pull requests. Its token is read-only, checkout
credentials are not retained, and required CI installs no model extras and
downloads no model snapshots. Hosted CI for the candidate remains unrun.
The current credential received 403 for the GitHub App installation API.
Third-party services, account-level app installations and externally configured
repository polling remain unverified. The owner should confirm these before
authorizing a push. No remote settings were changed.

## Suggested repository metadata

**Description** — VideoIQ — a local-first video intelligence prototype featuring
timestamp-aligned speech and OCR evidence, CLIP frame retrieval, multimodal
search, extractive summaries and seekable citations.

**Topics** — video-intelligence, video-processing, multimodal-ai, computer-vision,
ffmpeg, pyav, whisper, clip, ocr, tesseract, information-retrieval, temporal-retrieval,
video-summarization, fastapi, python, machine-learning.
