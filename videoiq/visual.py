"""Optional CLIP dual-encoder with a shared, normalized projection."""

import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from .schema import Evidence

CLIP_REVISION = "07f731b0c5a8788359c7d34d35f248f341159dbb"
CLIP_PROVIDER = f"Xenova/clip-vit-base-patch32@{CLIP_REVISION}"
CLIP_DIRECTORY = os.getenv("VIDEOIQ_CLIP_PATH")
MEAN = np.array([0.48145466, 0.4578275, 0.40821073], dtype=np.float32)
STD = np.array([0.26862954, 0.26130258, 0.27577711], dtype=np.float32)


def normalize(output: np.ndarray) -> np.ndarray:
    vector = np.asarray(output, dtype=np.float32).reshape(-1)
    if vector.size != 512 or not np.isfinite(vector).all():
        raise ValueError("Unexpected CLIP projection")
    norm = float(np.linalg.norm(vector))
    if norm == 0:
        raise ValueError("Empty CLIP projection")
    return vector / norm


def pixels(path: Path) -> np.ndarray:
    with Image.open(path) as source:
        image = source.convert("RGB")
        width, height = image.size
        scale = 224 / min(width, height)
        image = image.resize((round(width * scale), round(height * scale)), Image.Resampling.BICUBIC)
        x, y = (image.width - 224) // 2, (image.height - 224) // 2
        image = image.crop((x, y, x + 224, y + 224))
        rgb = np.asarray(image, dtype=np.float32) / 255
        return ((rgb - MEAN) / STD).transpose(2, 0, 1)[None].copy()


@lru_cache(maxsize=2)
def session(directory: str, kind: str):
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    return ort.InferenceSession(
        str(Path(directory) / "onnx" / f"{kind}_model_quantized.onnx"),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )


@lru_cache(maxsize=1)
def tokenizer(directory: str):
    from tokenizers import Tokenizer

    model = Tokenizer.from_file(str(Path(directory) / "tokenizer.json"))
    model.enable_truncation(max_length=77)
    return model


def output(model, name, inputs):
    return normalize(model.run([name], inputs)[0])


def build(root: Path, frames: list[Evidence], directory: str) -> None:
    if not frames:
        return
    model = session(directory, "vision")
    vectors = np.stack(
        [output(model, "image_embeds", {"pixel_values": pixels(root / str(item.frame))}) for item in frames]
    )
    np.save(root / "clip.npy", vectors, allow_pickle=False)


class VisualIndex:
    def __init__(self, path: Path, frames: list[Evidence], directory: str):
        self.frames = frames
        self.directory = directory
        self.matrix = np.load(path, allow_pickle=False)
        if self.matrix.shape != (len(frames), 512) or not np.isfinite(self.matrix).all():
            raise ValueError("Frame index dimensions do not match the CLIP provider")

    def rank(self, query: str, limit: int = 4) -> list[Evidence]:
        model = session(self.directory, "text")
        tokens = tokenizer(self.directory).encode(query)
        values = {
            "input_ids": np.asarray([tokens.ids], dtype=np.int64),
            "attention_mask": np.asarray([tokens.attention_mask], dtype=np.int64),
            "position_ids": np.arange(len(tokens.ids), dtype=np.int64)[None],
        }
        vector = output(model, "text_embeds", {item.name: values[item.name] for item in model.get_inputs()})
        scores = self.matrix @ vector
        return [self.frames[i] for i in np.argsort(-scores, kind="stable")[:limit]]
