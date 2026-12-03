# Temporal alignment

The report timeline is seconds from container start. For a decoded frame,
`t = PTS × time_base − format.start_time`. This calculation retains variable
frame timestamps. Accuracy remains bounded by sampled frame cadence. OCR inherits
the sampled frame time as a point. Speech and subtitles carry an interval.
ASR starts at sample zero after FFmpeg rebases and pads the audio timeline.

An evidence ID derives from video identity, modality, interval, provider and literal
content or selected frame reference. Report checks enforce same-video scope and
interval bounds. Citations must match the stored modality, interval and exact excerpt.
Chapter windows contain evidence by start time. Temporal answers expose anchors and
neighbors. A two-second neighborhood suggests simultaneity and can include unrelated content.

Gold scoring uses 0.5 temporal IoU for spoken intervals, [0,1] or [6,7] s for visual
points, and 0.5 s tolerance for hard cuts. Browser testing checks the native player
time after clicking a real 6 s OCR citation. It does not establish a seek error bound
for every format, edit list or container start offset.
