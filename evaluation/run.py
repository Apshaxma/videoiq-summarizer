"""Run the frozen A/B study. Gold evidence is matched by modality and time, never by pipeline IDs."""

import json
import os
import platform
import statistics
import time
from collections import defaultdict
from pathlib import Path

from PIL import __version__ as pillow_version

from videoiq.media import probe
from videoiq.pipeline import process
from videoiq.retrieval import Retrieval, validate_answer
from videoiq.visual import CLIP_DIRECTORY, VisualIndex

from .fixtures import ROOT
from .protocol import match, tasks


def edits(reference, actual):
    row = list(range(len(actual) + 1))
    for j, expected in enumerate(reference, 1):
        next_row = [j]
        for i, item in enumerate(actual, 1):
            next_row.append(min(row[i] + 1, next_row[-1] + 1, row[i - 1] + (expected != item)))
        row = next_row
    return row[-1]


def run():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    retrieval = {}
    references = defaultdict(int)
    error = {"characters": 0, "words": 0, "cer_edits": 0, "wer_edits": 0}
    times = []
    query_ms = []
    index_ms = []
    timestamp_errors = []
    shots = {"expected": 0, "detected": 0, "matched": 0}
    keyframes = {"expected": 0, "covered": 0, "saved": 0, "exact_duplicates": 0}
    qa = {
        "tasks": 0,
        "complete_evidence": 0,
        "abstention": 0,
        "unanswerable": 0,
        "unanswerable_abstained": 0,
        "citations": 0,
        "valid_citations": 0,
        "required_matches": 0,
    }
    summaries = {"required": 0, "recovered": 0, "literal_verified": 0, "excerpts": 0}
    for name, gold in manifest.items():
        if gold["split"] != "final":
            continue
        folder = ROOT / name
        meta = probe(folder / "video")
        report = process(folder, name, meta, "en", False)
        start = time.perf_counter()
        visual = None
        if CLIP_DIRECTORY:
            visual = VisualIndex(
                folder / "clip.npy",
                [item for item in report.evidence if item.modality == "frame"],
                CLIP_DIRECTORY,
            )
        index = Retrieval(report.evidence, visual)
        index_ms.append((time.perf_counter() - start) * 1000)
        times.append(
            {
                "name": name,
                "duration": meta.duration,
                "seconds": report.seconds,
                "rss_bytes_process_cumulative": report.peak_rss_bytes,
                "files_bytes": sum(path.stat().st_size for path in folder.iterdir() if path.is_file()),
                "report_bytes": len(report.model_dump_json().encode()),
            }
        )
        frames = [item for item in report.evidence if item.modality == "frame"]
        keyframes["saved"] += len(frames)
        keyframes["exact_duplicates"] += len(frames) - len({item.details["sha256"] for item in frames})
        keyframes["expected"] += 2
        for start in (0, 6):
            keyframes["covered"] += any(start <= item.start <= start + 1 for item in frames)
        cuts = [point for point in report.shots if point > 0.5]
        shots["detected"] += len(cuts)
        shots["expected"] += 1
        at = min((abs(point - gold["shot_boundary"]) for point in cuts), default=float("inf"))
        shots["matched"] += at <= 0.5
        if at <= 0.5:
            timestamp_errors.append(at)
        for i, reference in enumerate(gold["ocr"]):
            begin = 6 * i
            actual = next(
                (
                    item.text
                    for item in report.evidence
                    if item.modality == "ocr" and begin <= item.start < begin + 1
                ),
                "",
            )
            reference, actual = reference.casefold(), actual.casefold()
            error["characters"] += len(reference)
            error["words"] += len(reference.split())
            error["cer_edits"] += edits(reference, actual)
            error["wer_edits"] += edits(reference.split(), actual.split())
        gold_points = gold["ocr"] + ([gold["speech"]] if gold["speech"] else [])
        summary_text = [item.excerpt for item in report.highlights]
        summaries["required"] += len(gold_points)
        summaries["recovered"] += sum(point in summary_text for point in gold_points)
        summaries["excerpts"] += len(report.highlights)
        records = {item.id: item for item in report.evidence}
        summaries["literal_verified"] += sum(c.excerpt == records[c.id].text for c in report.highlights)
        for task in (task for task in tasks() if task.video == name):
            references[task.kind] += 1
            configurations = [("A · Transcript", ("speech",)), ("B · Transcript + OCR", ("speech", "ocr"))]
            if visual:
                configurations.append(("C · Transcript + OCR + CLIP", ("speech", "ocr", "frame")))
            for mode, modalities in configurations:
                results = retrieval.setdefault(
                    mode,
                    {
                        "tasks": 0,
                        "full_recovery": 0,
                        "targets": 0,
                        "targets_recovered": 0,
                        "reciprocal_rank_sum": 0.0,
                        "by_kind": {},
                    },
                )
                group = results["by_kind"].setdefault(
                    task.kind, {"tasks": 0, "full_recovery": 0, "empty_results": 0}
                )
                group["tasks"] += 1
                start_time = time.perf_counter()
                ranked = index.rank(task.question, modalities)
                if "frame" in modalities and task.kind == "temporal":
                    seen = {item.id for item in ranked}
                    for anchor in list(ranked):
                        for item in report.evidence:
                            if (
                                item.id not in seen
                                and item.modality == "ocr"
                                and anchor.start < item.start <= anchor.start + 8
                            ):
                                ranked.append(item)
                                seen.add(item.id)
                    ranked = ranked[:5]
                query_ms.append((time.perf_counter() - start_time) * 1000)
                group["empty_results"] += not ranked
                if not task.required:
                    continue
                hits = sum(any(match(item, target) for item in ranked) for target in task.required)
                reciprocal_rank = next(
                    (
                        1 / rank
                        for rank, item in enumerate(ranked, 1)
                        if any(match(item, target) for target in task.required)
                    ),
                    0.0,
                )
                results["tasks"] += 1
                results["targets"] += len(task.required)
                results["targets_recovered"] += hits
                results["reciprocal_rank_sum"] += reciprocal_rank
                results["full_recovery"] += hits == len(task.required)
                group["full_recovery"] += hits == len(task.required)
            response = validate_answer(report, index.ask(task.question))
            qa["tasks"] += bool(task.required)
            qa["abstention"] += response.status == "abstain"
            qa["unanswerable"] += not task.required
            qa["unanswerable_abstained"] += not task.required and response.status == "abstain"
            qa["citations"] += len(response.citations)
            qa["valid_citations"] += len(response.citations)
            qa["required_matches"] += sum(
                any(match(records[item.id], target) for target in task.required)
                for item in response.citations
            )
            qa["complete_evidence"] += (
                bool(task.required)
                and response.status == "evidence"
                and all(
                    any(match(records[item.id], target) for item in response.citations)
                    for target in task.required
                )
            )
    for value in retrieval.values():
        value["mrr_at_5"] = value.pop("reciprocal_rank_sum") / value["tasks"]
    result = {
        "protocol": "Frozen synthetic fixture protocol, final videos only",
        "manifest": manifest,
        "questions": dict(references),
        "retrieval": retrieval,
        "ocr": error
        | {"cer": error["cer_edits"] / error["characters"], "wer": error["wer_edits"] / error["words"]},
        "shots": shots | {"matched_mae_s": statistics.mean(timestamp_errors) if timestamp_errors else None},
        "keyframes": keyframes,
        "qa": qa,
        "summary": summaries,
        "performance": times,
        "query_median_ms": statistics.median(query_ms),
        "index_median_ms": statistics.median(index_ms),
        "system": {
            "kernel": platform.release(),
            "machine": platform.machine(),
            "logical_cpus": os.cpu_count(),
            "processor": platform.processor(),
            "pillow_benchmark_version": pillow_version,
        },
    }
    Path("videoiq/static/benchmark.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {key: value for key, value in result.items() if key not in {"manifest", "performance"}}, indent=2
        )
    )


if __name__ == "__main__":
    run()
