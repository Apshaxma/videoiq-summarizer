# Privacy

Processing and model inference operate on local files. Optional model acquisition
downloads weights from their source during setup. Uploaded inputs remain in the
data directory until deletion. SQLite stores filenames, metadata, evidence,
transcript excerpts and up to 50 recent Q&A results per video. Raw audio scratch
files are removed after inference. Keyframes, OCR data and optional embeddings
persist with the report. Video deletion removes app-visible records and linked
files. Storage-layer deletion is ordinary deletion and can leave remnants in
SQLite pages, system backups or filesystem snapshots. Application logs describe
requests and states; keep local logs private.
