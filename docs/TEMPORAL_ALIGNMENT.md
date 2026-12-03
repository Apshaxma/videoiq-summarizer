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

The audit measured all three speech samples with ffprobe and extracted PCM.
Container audio and video streams start at zero. Audio uses a 1/22050 time
base and video uses 1/1000000. Twenty-millisecond RMS windows detected the
same 1.20 s onset in each extracted 16 kHz, 12 s WAV. WAV offset preservation,
existing VFR and offset regressions, and the common ASR start of zero support
an ASR segmentation explanation for this fixture. The imported beginning is
a designed onset and its end is an annotation bound, not a forced alignment.
No fixed timestamp correction was applied. Browser verification independently
sought to 6 s within its 200 ms assertion budget.
