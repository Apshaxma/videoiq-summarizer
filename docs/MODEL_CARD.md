# Model card

| Component | Source and settings |
|---|---|
| ASR | [Systran Faster Whisper base.en](https://huggingface.co/Systran/faster-whisper-base.en/tree/3d3d5dee26484f91867d81cb899cfcf72b96be6c), MIT. Original checkpoint OpenAI Whisper base.en, converted to CTranslate2. CPU int8, two threads, beam 3, VAD off, previous-text conditioning off. English is the tested configuration. |
| OCR | Tesseract 5.5.0 with distribution English data (Ubuntu package 1:4.1.0-2build1). Tesseract and tessdata are Apache-2.0. PSM 11 and confidence floor 30. Small fonts, dense tables, code punctuation, handwriting and formulas degrade results. |
| CLIP | [Xenova CLIP ViT-B/32 ONNX](https://huggingface.co/Xenova/clip-vit-base-patch32/tree/07f731b0c5a8788359c7d34d35f248f341159dbb), MIT per model card. Separate quantized text and image encoders on CPU, standardized 224 crop and L2-normalized 512-dimensional output. Experimental within-video candidate retrieval. |

Use only trusted snapshots. `evaluation/operations-results.json` records SHA-256
checksums of the downloaded model files used in verification. Model loading occurs
on first use. The job subprocess lifecycle reloads ASR and vision on each fresh
job, which trades warm throughput for killability and cleanup.

The verification environment used Faster Whisper 1.2.1 and CTranslate2 4.6.0.
Confirm that the acquisition command created all four snapshot files. If the
Hub CLI skips a file, fetch it from the pinned model revision and compare its
SHA-256 with the operations output. A missing configuration file can allow the
model to load and then fail once decoding starts.

Independent verification repeated real CLIP CPU inference from the pinned
model. The CLIP score is a within-video ranking signal on these fixtures.
No threshold was calibrated, and frame relevance does not verify a textual
answer or establish that a question is answerable.
