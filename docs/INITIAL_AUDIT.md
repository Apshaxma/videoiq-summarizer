# Original engineering audit

Scope is main at 791437a03fcd3ec5c2ec0e6509d23f01544aba46. Both reachable commits were inspected. There are seven tracked files and no tracked workflows, Docker configuration, tests, or evaluation data. The commit subject mentions deployment. It establishes no active integration or hosted runtime. The public GitHub Deployments endpoint returned zero visible deployments; private integrations were outside access.

| Finding | Evidence at the reference commit |
|---|---|
| 1 | rag.py fits two independent TF-IDF vocabularies. A two-feature corpus and one-feature query cause a matrix shape error. Equal feature counts can still represent different terms. |
| 2 | rag.py independently catches each Gemini failure and can mix providers or dimensions within a question. |
| 3 | ask_question embeds the complete corpus on every call. |
| 4 | README claims FAISS. rag.py uses exact NumPy cosine similarity. |
| 5 | build_chunks emits text with rounded start markers. It discards end times and durable identifiers. |
| 6 | summarize_transcript sends the entire transcript in one request. |
| 7 | json.loads verifies syntax only. |
| 8 | The timestamp rule is prompt text. There is no post-generation check. |
| 9 | README advertises speaker-level quotes. Whisper output has no speaker labels. |
| 10 | The active pipeline extracts audio only. |
| 11 | app.py creates and writes a temporary video on every rerun with an upload. Cleanup runs inside the Summarize branch only. |
| 12 | Failed audio extraction or transcription can leave the WAV behind. |
| 13 | FFmpeg has no timeout, byte cap or duration guard. |
| 14 | getvalue reads the whole upload as bytes. |
| 15 | The sidebar writes an API key into process-wide environment state. |
| 16 | Session output is only replaced after a successful summary. Upload replacement and failed runs can display stale output. |
| 17 | requirements.txt uses lower bounds with no lock. |
| 18 | The code uses google-generativeai and defaults to Gemini 1.5 Flash. Google marks the SDK deprecated and unmaintained. Hosted model availability and historical behavior were not exercised. |
| 19 | No tracked tests, dataset, CI workflows or Docker files appear in either reachable commit. |

Engineering score (out of 100), in rubric order: functionality 5/15, architecture 5/15, depth 3/15, testing 1/15, evaluation 0/10, security 2/10, docs 4/10, deployment 0/5, UX 2/5. **22/100.** Credit reflects a runnable-shaped transcript prototype and setup instructions, with deductions tied to the findings above.

The fallback failure was reproduced locally using the original fit-per-input
procedure. A two-term corpus and one-term query yielded shapes (1, 2) and (1, 1)
and a matrix dimension error. [Google SDK support table](https://ai.google.dev/gemini-api/docs/libraries).
