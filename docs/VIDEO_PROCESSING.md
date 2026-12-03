# Video processing

Recognized container signatures are ISO BMFF, EBML and AVI. FFprobe is forced to the
matching demuxer and reports the container metadata, codec names and stream inventory.
Accepted codecs depend on the deployed FFmpeg/PyAV build and browser. The worker
rejects sources with zero timestamped decoded frames. Missing required duration,
frame rate or dimensions are ingest errors.

The frame worker decodes in presentation order via PyAV. It evaluates histograms
about five times per second, using half the L1 distance between unit-mass RGB
histograms. The method uses a 0.37 threshold and 0.5 s minimum cut separation.
The first retained sample in a nonblack shot, plus meaningful changes in long static
intervals, can produce thumbnails. An 8×8 difference hash suppresses closely
similar periodic samples. Rotation is applied before analysis. Samples use aspect-ratio
preserving resizing. OCR is run against contrast-adjusted grayscale with optional
upscaling, and the stored TSV includes boxes and confidences in the OCR coordinate frame.

Whisper uses mono signed 16-bit PCM at 16 kHz. FFmpeg pads initial offsets on the
shared timeline. Automatic speech detection does not prefilter the waveform by energy.
SRT/VTT imports use their supplied timings and take precedence over model inference.

The independent panel challenge exposed RGB histogram sensitivity. All 24
similar-background cuts were missed even though periodic/difference-hash
sampling preserved all 28 card intervals. Decode now rechecks actual frame
dimensions before copying pixels to RGB. This limits downstream allocation
and leaves native decoder allocation subject to process isolation.
