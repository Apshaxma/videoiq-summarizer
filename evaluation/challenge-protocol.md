# Frozen challenge protocol

Four original compressed operator-panel mockups, seven authored scenes per video.
Imported subtitle tracks are authored evidence and have no backing audio. The
silent tide panel has no transcript. Synthetic fixtures and authored gold only.
Freeze top K at 5. Evaluate text/visual modality exact match, speech IoU at
least 0.5, and point timestamps within the annotated interval. OCR and speech
targets also require the expected literal phrase after case and punctuation
normalization. Each result can satisfy at most one distinct target per task.
Appearance items require the annotated frame and are scored separately from answers.

Five configurations use the same corpus. A is speech, B adds OCR, C adds bounded
temporal expansion to B, D adds CLIP to B, E adds temporal expansion to D.
Expansion only applies to authored temporal questions, retrieves forward OCR
neighbors within eight seconds of the first retrieved OCR anchor, and fits
inside five results. Track complete tasks, target recall, precision over
results for answerable tasks, first relevant reciprocal rank and unknown
frame candidates. Report median measured rank latency separately. No threshold
tuning or model selection on this challenge.

For answer outputs, report target coverage, all-citation integrity, applicable
quote completeness and explicit abstention separately. Count evidence-status
answers to known-unanswerable prompts as false positives. An exact quote can
be irrelevant to the prompt. No independent human adjudication. Summary
coverage compares authored excerpts with secondary repetitions counted explicitly.
For cuts use one-to-one matching within 0.5 s of first PTS in each scene.
