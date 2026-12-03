"""Render original audit cards, timestamps and test inputs from the frozen manifest."""

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).parent
CASES = json.loads((BASE / "challenge.json").read_text())
ROOT = BASE / "generated" / "challenge"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def clock(value):
    return f"00:00:{value:02d},000"


def generate():
    for number, (name, case) in enumerate(CASES.items()):
        folder = ROOT / name
        folder.mkdir(parents=True, exist_ok=True)
        for i, (label, color, shape) in enumerate(case["scenes"]):
            background = ["#e0e4ed", "#1b2532", "#ede6d5", "#3c4146"][number]
            image = Image.new("RGB", (640, 360), background)
            draw = ImageDraw.Draw(image)
            x = 95 if i % 2 else 455
            y = 184 if number % 2 else 125
            box = (x - 58, y - 58, x + 58, y + 58)
            if shape == "square":
                draw.rectangle(box, fill=color)
            elif shape == "circle":
                draw.ellipse(box, fill=color)
            elif shape == "diamond":
                draw.polygon([(x, y - 68), (x + 68, y), (x, y + 68), (x - 68, y)], fill=color)
            else:
                draw.polygon([(x, y - 68), (x + 68, y + 55), (x - 68, y + 55)], fill=color)
            font = ImageFont.truetype(FONT, [23, 26, 20, 29][number])
            ink = ["#192629", "#deeaff", "#61594d", "#c7ccd0"][number]
            draw.text((24 if i % 2 == 0 else 110, 253 if number % 2 else 292), label, fill=ink, font=font)
            image.save(folder / f"{i + 1:02d}.png")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-framerate",
                "1/5",
                "-i",
                str(folder / "%02d.png"),
                "-vf",
                "fps=6",
                "-c:v",
                "libx264",
                "-crf",
                "31",
                "-threads",
                "2",
                "-pix_fmt",
                "yuv420p",
                "-f",
                "mp4",
                str(folder / "video"),
            ],
            check=True,
        )
        if case["speech"]:
            (folder / "transcript").write_text(
                "\n\n".join(
                    f"{i}\n{clock(start)} --> {clock(end)}\n{line}"
                    for i, (start, end, line) in enumerate(case["speech"], 1)
                )
                + "\n"
            )


if __name__ == "__main__":
    generate()
