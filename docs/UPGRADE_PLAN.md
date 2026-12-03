# Upgrade plan

On the isolated upgrade/v2 branch, replace the active Streamlit entry point with a loopback FastAPI workspace and a supervised local worker. Validate and spool uploaded bytes before accepting media. Use decoded presentation timestamps, sparse content-based shot samples, literal OCR and optionally local speech inference. Persist outputs in SQLite and serve browser media with ranges.

Build per-modality lexical indexes on first use and fuse ranks. Create summaries from literal evidence and expose timestamp citations that resolve against one video's report. Evaluate with independently checkable generated fixtures and mark missing inference and human adjudication explicitly. Audit the resulting implementation separately from the baseline.

Repository history shows no automatic publication configuration. External repository integrations require authenticated access and remain unverified. Keep all work local.
