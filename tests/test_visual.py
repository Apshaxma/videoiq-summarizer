import os
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from videoiq.pipeline import evidence
from videoiq.retrieval import Retrieval
from videoiq.visual import VisualIndex, build, normalize, pixels


def test_clip_preprocessing_and_projection(tmp_path):
    path = tmp_path / "slide.png"
    Image.new("RGB", (400, 250), "red").save(path)
    projected = pixels(path)
    assert projected.shape == (1, 3, 224, 224)
    assert projected.dtype == np.float32
    assert projected[0, 0].mean() > projected[0, 1].mean()
    assert np.linalg.norm(normalize(np.ones((1, 512)))) == pytest.approx(1)
    for invalid in (np.zeros(512), np.ones(511), np.full(512, np.nan)):
        with pytest.raises(ValueError):
            normalize(invalid)


def test_bad_index_and_provider_failure(tmp_path, monkeypatch):
    item = evidence("id", "frame", 0, 0, "test", frame="frame.jpg")
    file = tmp_path / "clip.npy"
    np.save(file, np.zeros((1, 511)), allow_pickle=False)
    with pytest.raises(ValueError):
        VisualIndex(file, [item], str(tmp_path))
    np.save(file, np.ones((1, 512)), allow_pickle=False)
    index = VisualIndex(file, [item], str(tmp_path))

    def unavailable(*_args):
        raise RuntimeError("test failure")

    monkeypatch.setattr(index, "rank", unavailable)
    assert Retrieval([], index).rank("question", ("frame",)) == []


@pytest.mark.skipif(not os.getenv("VIDEOIQ_CLIP_PATH"), reason="Requires operator-supplied CLIP models")
def test_real_clip_inference(tmp_path):
    directory = os.environ["VIDEOIQ_CLIP_PATH"]
    paths = [Path(tmp_path / f"frame-{i}.jpg") for i in range(2)]
    for path, color in zip(paths, ("red", "blue"), strict=True):
        Image.new("RGB", (300, 230), color).save(path)
    frames = [evidence("id", "frame", i, i, "test", frame=path.name) for i, path in enumerate(paths)]
    build(tmp_path, frames, directory)
    visual = VisualIndex(tmp_path / "clip.npy", frames, directory)
    np.testing.assert_allclose(np.linalg.norm(visual.matrix, axis=1), [1, 1], atol=1e-5)
    assert visual.rank("a red image")[0].frame == paths[0].name
    assert visual.rank("a blue image")[0].frame == paths[1].name
