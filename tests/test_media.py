import shutil
import subprocess

import pytest

from videoiq.media import extract_audio, metadata, probe, signature
from videoiq.pipeline import process, subtitles


def test_signature_and_mime(sample):
    assert signature(sample) == "mov"
    assert probe(sample).audio_codec is None
    with pytest.raises(ValueError, match="Content type"):
        probe(sample, "video/webm")


@pytest.mark.parametrize("contents", [b"", b"x", b"1111ftyp1111"])
def test_malformed(tmp_path, contents):
    path = tmp_path / "broken"
    path.write_bytes(contents)
    with pytest.raises(ValueError):
        probe(path)


def test_metadata_failures():
    with pytest.raises(ValueError):
        metadata({"streams": [{"codec_type": "audio"}]}, "mov")
    with pytest.raises(ValueError):
        metadata({"streams": [{"codec_type": "video"}], "format": {"format_name": "mov"}}, "mov")


def test_silent_report_and_literal_import(sample):
    transcript = sample.parent / "transcript"
    transcript.write_text("WEBVTT\n\n00:00.100 --> 00:01.750\nCeramic coating prevents corrosion.\n")
    report = process(sample.parent, "demo", probe(sample), "", False)
    assert report.evidence[0].modality == "frame"
    assert report.evidence[0].start == 0
    assert report.overview[0].excerpt == "Ceramic coating prevents corrosion."
    assert report.overview[0].start == 0.1
    assert report.overview[0].end == 1.75


@pytest.mark.parametrize(
    "contents",
    [
        "00:00.000 --> 00:06.000\nBeyond duration",
        "00:66.000 --> 00:67.000\nMissing",
        "not subtitles",
        "WEBVTT",
    ],
)
def test_invalid_subtitles(tmp_path, contents):
    path = tmp_path / "transcript"
    path.write_text(contents)
    with pytest.raises(ValueError):
        subtitles(path, "video", 5)


def test_audio_offset_and_pcm(tmp_path):
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg is required")
    path = tmp_path / "video"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=navy:size=320x240:rate=8",
            "-itsoffset",
            "1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=500:duration=1",
            "-t",
            "2.5",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            "-f",
            "mp4",
            str(path),
        ],
        check=True,
    )
    audio = tmp_path / "audio.wav"
    extract_audio(path, audio, probe(path))
    import wave

    with wave.open(str(audio)) as samples:
        assert (samples.getnchannels(), samples.getsampwidth(), samples.getframerate()) == (1, 2, 16000)
        assert samples.readframes(12000) == b"\0" * 24000
        assert samples.readframes(20000) != b"\0" * 40000


def test_variable_rate_and_offset(tmp_path):
    from videoiq.pipeline import frames

    path = tmp_path / "video"
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg is required")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=navy:size=320x240:r=8:d=2",
            "-f",
            "lavfi",
            "-i",
            "color=white:size=320x240:r=16:d=2",
            "-filter_complex",
            "[0:v][1:v]concat=n=2:v=1:a=0",
            "-fps_mode",
            "vfr",
            "-output_ts_offset",
            "1",
            "-c:v",
            "libx264",
            "-f",
            "mp4",
            str(path),
        ],
        check=True,
    )
    meta = probe(path)
    assert meta.variable_rate
    assert meta.origin == pytest.approx(1, abs=0.05)
    samples, cuts = frames(path, tmp_path, meta, "vfr")
    assert len(samples) == 2
    assert cuts == pytest.approx([0, 2], abs=0.25)
