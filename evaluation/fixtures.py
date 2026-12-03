"""Generate original synthetic slides, hand-authored subtitles, and optional synthetic speech."""

import hashlib
import json
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent / "generated"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CASES = [
    (
        "orbital",
        "Orbital stabilizers operate automatically.",
        "OXIDE RESERVE 42",
        "NIGHT TRANSFER",
        "Cyan",
        "triangle",
    ),
    (
        "aquifer",
        "Aquifer filtration removes sediment.",
        "INTAKE LIMIT 17",
        "FILTER CHECK",
        "Orange",
        "circle",
    ),
    (
        "kiln",
        "Ceramic annealing reduces thermal strain.",
        "FIRING PLAN 86",
        "COOLING CYCLE",
        "Limegreen",
        "square",
    ),
    (
        "pollinator",
        "Pollinator corridors shelter migrating insects.",
        "NECTAR ZONE 31",
        "MIGRATION MAP",
        "Violet",
        "triangle",
    ),
    (
        "switchyard",
        "Transformer isolation protects maintenance crews.",
        "BREAKER LOCK 54",
        "RELAY REVIEW",
        "Orangered",
        "circle",
    ),
    (
        "archive",
        "Archival compression preserves redundant patterns.",
        "MICROFILM BAY 23",
        "CATALOG TRANSFER",
        "Gold",
        "square",
    ),
    (
        "navigation",
        "Dead reckoning estimates position from motion.",
        "COMPASS OFFSET 12",
        "HARBOR APPROACH",
        "DeepSkyBlue",
        "triangle",
    ),
    ("silent", "", "FROST SENSOR 63", "OVERNIGHT MONITOR", "Magenta", "circle"),
]


def command(*args):
    subprocess.run(args, check=True, capture_output=True)


def slide(path, headline, color, shape, second):
    image = Image.new("RGB", (960, 540), "#d8edf8" if second else "#11182b")
    draw = ImageDraw.Draw(image)
    draw.text((54, 66), headline, font=ImageFont.truetype(FONT, 54), fill="#172947" if second else "#f1efff")
    if not second:
        if shape == "circle":
            draw.ellipse((345, 220, 615, 470), fill=color)
        elif shape == "square":
            draw.rectangle((350, 220, 610, 480), fill=color)
        else:
            draw.polygon([(480, 205), (325, 470), (635, 470)], fill=color)
    image.save(path)


def generate(synthesize=False):
    ROOT.mkdir(exist_ok=True)
    manifest = {}
    for name, speech, first, second, color, shape in CASES:
        folder = ROOT / name
        folder.mkdir(exist_ok=True)
        one, two = folder / "a.png", folder / "b.png"
        slide(one, first, color, shape, False)
        slide(two, second, color, shape, True)
        audio = []
        if speech and synthesize:
            wav = folder / "voice.wav"
            command("espeak-ng", "-v", "en-us", "-s", "145", "-w", str(wav), speech)
            audio = ["-i", str(wav), "-map", "2:a", "-af", "adelay=1200,apad", "-c:a", "aac"]
        video = folder / "video"
        command(
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-loop",
            "1",
            "-framerate",
            "8",
            "-t",
            "6",
            "-i",
            str(one),
            "-loop",
            "1",
            "-framerate",
            "12",
            "-t",
            "6",
            "-i",
            str(two),
            *audio,
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            "[0:v][1:v]concat=n=2:v=1:a=0[v]",
            "-map",
            "[v]",
            "-t",
            "12",
            "-fps_mode",
            "vfr",
            "-threads",
            "2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-f",
            "mp4",
            str(video),
        )
        transcript = folder / "transcript"
        if speech:
            transcript.write_text(f"1\n00:00:01,200 --> 00:00:05,500\n{speech}\n")
        manifest[name] = {
            "sha256": hashlib.sha256(video.read_bytes()).hexdigest(),
            "duration_nominal": 12,
            "size_bytes": video.stat().st_size,
            "split": "dev" if name == "orbital" else "final",
            "speech": speech,
            "audio": "eSpeak NG en-us" if speech and synthesize else "silent",
            "ocr": [first, second],
            "shot_boundary": 6,
            "shape": shape,
            "color": color,
        }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    generate(os.getenv("VIDEOIQ_SYNTHETIC_SPEECH") == "1")
