"""Run the frozen challenge without modifying the original regression benchmark."""

import json
import statistics
import time
from pathlib import Path

from videoiq.media import probe
from videoiq.pipeline import process
from videoiq.retrieval import Retrieval, validate_answer
from videoiq.visual import CLIP_DIRECTORY, VisualIndex

from .challenge_media import CASES, ROOT
from .run import edits

CONFIGS = {
    "A": (False, False, False),
    "B": (True, False, False),
    "C": (True, False, True),
    "D": (True, True, False),
    "E": (True, True, True),
}


def normalize(text):
    return " ".join("".join(char if char.isalnum() else " " for char in text.casefold()).split())


def match(item, target):
    mode, start, end, phrase = target
    if item.modality != mode:
        return False
    if mode == "frame":
        return start <= item.start <= end
    if normalize(phrase) not in normalize(item.text):
        return False
    if mode == "ocr":
        return start <= item.start <= end
    overlap = max(0, min(item.end, end) - max(item.start, start))
    return overlap / (max(item.end, end) - min(item.start, start)) >= 0.5


def assigned(items, gold):
    owners = {}

    def assign(index, visited):
        for j, item in enumerate(items):
            if j in visited or not match(item, gold[index]):
                continue
            visited.add(j)
            if j not in owners or assign(owners[j], visited):
                owners[j] = index
                return True
        return False

    return sum(assign(i, set()) for i in range(len(gold)))


def expand(ranked, evidence):
    anchor = next((item for item in ranked if item.modality == "ocr"), None)
    if anchor is None:
        return ranked
    used = {item.id for item in ranked}
    neighbors = [
        item
        for item in evidence
        if item.modality == "ocr" and item.id not in used and 0 < item.start - anchor.start <= 8
    ]
    position = ranked.index(anchor) + 1
    return (ranked[:position] + neighbors[:2] + ranked[position:])[:5]


def run(destination):
    if not CLIP_DIRECTORY:
        raise RuntimeError("Set VIDEOIQ_CLIP_PATH to the pinned model")
    results = {name: {"by_category": {}, "tasks": []} for name in CONFIGS}
    answers = []
    videos = {}
    for video, case in CASES.items():
        root = ROOT / video
        report = process(root, video, probe(root / "video"), "en", False)
        frames = [item for item in report.evidence if item.modality == "frame"]
        begin = time.perf_counter()
        index = Retrieval(report.evidence, VisualIndex(root / "clip.npy", frames, CLIP_DIRECTORY))
        index_ms = 1000 * (time.perf_counter() - begin)
        pool = {item.id: item for item in report.evidence}
        located = []
        distances = []
        for cut in (5, 10, 15, 20, 25, 30):
            remaining = [point for point in report.shots if point not in located and abs(point - cut) <= 0.5]
            if remaining:
                winner = min(remaining, key=lambda point: abs(point - cut))
                located.append(winner)
                distances.append(abs(cut - winner))
        chars = 0
        errors = 0
        for i, (reference, _color, _shape) in enumerate(case["scenes"]):
            hits = [
                item.text
                for item in report.evidence
                if item.modality == "ocr" and 5 * i <= item.start < 5 * (i + 1)
            ]
            left = normalize(reference)
            right = normalize(hits[0]) if hits else ""
            chars += len(left)
            errors += edits(left, right)
        gold_lines = [normalize(line[2]) for line in case["speech"]]
        gold_lines.extend(normalize(line[0]) for line in case["scenes"])
        summary = [normalize(item.excerpt) for item in report.highlights]
        videos[video] = {
            "frames": len(frames),
            "cuts": len([point for point in report.shots if point > 0.5]),
            "cuts_matched": len(located),
            "cut_errors_s": distances,
            "characters": chars,
            "ocr_edits": errors,
            "seconds": report.seconds,
            "index_ms": index_ms,
            "peak_rss": report.peak_rss_bytes,
            "embedding_bytes": (root / "clip.npy").stat().st_size,
            "summary_gold": len(set(gold_lines)),
            "summary_covered": len(set(summary) & set(gold_lines)),
            "summary_duplicates": len(summary) - len(set(summary)),
        }
        for category, question, gold in case["tasks"]:
            for config, (ocr, clip, temporal) in CONFIGS.items():
                modalities = ("speech",) + (("ocr",) if ocr else ()) + (("frame",) if clip else ())
                begin = time.perf_counter()
                ranked = index.rank(question, modalities, 5)
                if temporal and category == "temporal":
                    ranked = expand(ranked, report.evidence)
                elapsed = 1000 * (time.perf_counter() - begin)
                assert len(ranked) <= 5
                matched = assigned(ranked, gold)
                result = results[config]
                result["tasks"].append(
                    {
                        "video": video,
                        "category": category,
                        "required": len(gold),
                        "matched": matched,
                        "results": len(ranked),
                        "rr": next(
                            (
                                1 / k
                                for k, item in enumerate(ranked, 1)
                                if any(match(item, target) for target in gold)
                            ),
                            0,
                        ),
                        "latency_ms": elapsed,
                        "irrelevant_frames": sum(
                            item.modality == "frame" and not any(match(item, target) for target in gold)
                            for item in ranked
                        ),
                    }
                )
            answer = validate_answer(report, index.ask(question))
            cited = [pool[c.id] for c in answer.citations]
            answers.append(
                {
                    "video": video,
                    "category": category,
                    "question": question,
                    "status": answer.status,
                    "target_hits": assigned(cited, gold),
                    "required": len(gold),
                    "citations": len(cited),
                    "cited": [[item.modality, item.start, item.end, item.text] for item in cited],
                }
            )
    for result in results.values():
        tasks = result["tasks"]
        known = [item for item in tasks if item["required"]]
        result.update(
            complete=sum(item["matched"] == item["required"] for item in known),
            targets=sum(item["matched"] for item in known),
            required=sum(item["required"] for item in known),
            mrr=statistics.mean(item["rr"] for item in known),
            precision=sum(item["matched"] for item in known) / max(1, sum(item["results"] for item in known)),
            latency_ms=statistics.median(item["latency_ms"] for item in tasks),
            irrelevant_frames=sum(item["irrelevant_frames"] for item in tasks),
        )
        for category in {item["category"] for item in known}:
            group = [item for item in known if item["category"] == category]
            result["by_category"][category] = [
                sum(item["matched"] == item["required"] for item in group),
                len(group),
            ]
    Path(destination).write_text(
        json.dumps({"retrieval": results, "answers": answers, "videos": videos}, indent=2) + "\n"
    )


if __name__ == "__main__":
    import sys

    run(sys.argv[1])
