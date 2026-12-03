"""Ground truth and scoring choices derived from authored media, independent of pipeline output."""

from dataclasses import dataclass

from .fixtures import CASES


@dataclass
class Task:
    video: str
    kind: str
    question: str
    required: tuple[tuple[str, float, float], ...]


def tasks():
    for video, speech, heading, followup, _color, _shape in CASES:
        first, second = heading.split()[0].lower(), followup.split()[0].lower()
        spoken = (("speech", 1.2, 5.5),)
        first_ocr = (("ocr", 0.0, 1.0),)
        second_ocr = (("ocr", 6.0, 7.0),)
        if speech:
            anchor = speech.split()[0].lower()
            yield Task(video, "speech", f"What did the speaker say about {anchor}?", spoken)
            yield Task(
                video,
                "multimodal",
                f"What appeared about {first} while discussing {anchor}?",
                spoken + first_ocr,
            )
        yield Task(video, "ocr", f"What was the {first} value on screen?", first_ocr)
        yield Task(video, "ocr", f"What {second} text was written?", second_ocr)
        yield Task(video, "temporal", f"What was visible after {first}?", first_ocr + second_ocr)
        yield Task(video, "visual", "What shape appears in the first slide?", (("frame", 0.0, 1.0),))
        yield Task(video, "unanswerable", "What is the telephone number for penguin logistics?", ())
        yield Task(video, "unanswerable", "Where is the mahogany piano?", ())


def match(item, target):
    mode, start, end = target
    if item.modality != mode:
        return False
    if mode == "speech":
        common = max(0, min(item.end, end) - max(item.start, start))
        return common / (max(item.end, end) - min(item.start, start)) >= 0.5
    return start <= item.start <= end
