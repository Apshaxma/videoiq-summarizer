# Interview preparation

Use the learning guide, implementation and measured report to build answers from actual evidence.

## Media and audio

1. How do a container and a codec differ?
2. How do PTS and DTS differ?
3. How do B-frames affect decoding order?
4. Why does VFR invalidate frame-number timing?
5. What happens when the audio stream starts after the video stream?
6. How do you distinguish quiet speech from silence?
7. How does PCM resampling affect timestamp precision?
8. What provides playback support for an MKV file?
9. Why is MIME validation insufficient on its own?
10. How do rotation metadata and edit lists affect processing?

## Vision and OCR

1. Why use normalized color histograms?
2. How would you detect gradual transitions?
3. Why can repeated static slides produce duplicate keyframes?
4. How does a difference hash behave with flat images?
5. What controls keyframe selection cost?
6. How do you score shot boundaries with tolerance?
7. How do you map preprocessing coordinates back to a frame?
8. Why can Tesseract misread monospace code?
9. How do you calculate CER?
10. How should low-confidence visible text be presented?

## Retrieval and grounding

1. Why must TF-IDF use the same fit for corpus and query?
2. How would BM25 change quiet term weighting?
3. Why does cosine similarity need compatible projections?
4. What does CLIP contrastive training optimize?
5. Which aspects of CLIP are most affected by a center crop?
6. Why does RRF help when scores are incomparable?
7. When should temporal neighbor expansion be used?
8. How do you detect a duplicated statement with two timestamps?
9. Why are valid citations insufficient for factual correctness?
10. How would you test exhibit-level evidence support?
11. When should a video assistant abstain?
12. How do you distinguish OCR from genuine visual reasoning?

## Evaluation and systems

1. How do you freeze a video benchmark?
2. Why split by video rather than question?
3. How do template overlaps affect reported results?
4. What do Recall@K, MRR and temporal IoU measure?
5. How can ground truth require two modalities?
6. How would you measure unsupported claim rates?
7. What belongs in a synthetic dataset card?
8. How do you measure real-time factor and cold load separately?
9. Why supervise work in a separate process group?
10. How does SQLite help with restart recovery?
11. How do you invalidate an index safely?
12. How should API operators isolate native media parsers?
13. How do you test range playback and real citation seeking?
14. What remains after media deletion in a local database?
