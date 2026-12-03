import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def sample(tmp_path: Path) -> Path:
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
            "-t",
            "2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-f",
            "mp4",
            str(path),
        ],
        check=True,
    )
    return path
