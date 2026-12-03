import itertools
import re
from collections import defaultdict

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer  # type: ignore[import-untyped]

from .schema import Answer, Chapter, Evidence, Report, cite
from .visual import VisualIndex

TOKENS = re.compile(r"[\w-]+")
STOP = {
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "how",
    "was",
    "were",
    "did",
    "does",
    "the",
    "a",
    "an",
    "is",
    "on",
    "of",
    "to",
    "in",
    "and",
    "at",
    "with",
    "it",
}


class TextIndex:
    def __init__(self, items: list[Evidence]):
        self.items = items
        self.vectorizer = TfidfVectorizer(stop_words="english", sublinear_tf=True, ngram_range=(1, 2))
        try:
            self.matrix = self.vectorizer.fit_transform(item.text for item in items)
        except ValueError:
            self.matrix = None

    def rank(self, query: str, count: int = 12) -> list[Evidence]:
        if self.matrix is None:
            return []
        scores = (self.matrix @ self.vectorizer.transform([query]).T).toarray().ravel()
        return [self.items[i] for i in np.argsort(-scores, kind="stable")[:count] if scores[i] > 0]


class Retrieval:
    def __init__(self, evidence: list[Evidence], visual: VisualIndex | None = None):
        self.visual = visual
        self.indexes = {
            mode: TextIndex([item for item in evidence if item.modality == mode])
            for mode in ("speech", "ocr")
        }
        self.frames = [item for item in evidence if item.modality == "frame"]

    def rank(
        self, query: str, modalities: tuple[str, ...] = ("speech", "ocr"), limit: int = 5
    ) -> list[Evidence]:
        scores: dict[str, float] = defaultdict(float)
        records = {}
        for mode in modalities:
            if mode == "frame":
                try:
                    items = self.visual.rank(query) if self.visual else []
                except Exception:  # noqa: BLE001 - optional runtime boundary
                    items = []
            else:
                items = self.indexes[mode].rank(query)
            for rank, item in enumerate(items, start=1):
                scores[item.id] += 1 / (20 + rank)
                records[item.id] = item
        return [records[key] for key in sorted(scores, key=lambda key: (-scores[key], key))[:limit]]

    def ask(self, question: str) -> Answer:
        query = question.casefold()
        visual = bool(re.search(r"\b(diagram|shape|looks? like|color|colour|visual appearance)\b", query))
        temporal = re.search(r"\b(before|after)\b", query)
        mode = (
            ("ocr",)
            if re.search(r"\b(slide|visible|screen|ocr|displayed|written)\b", query)
            else (
                ("speech",)
                if re.search(r"\b(speaker|say|said|spoken|mention)\b", query)
                else ("speech", "ocr")
            )
        )
        if re.search(r"\b(while|during)\b", query) and not temporal:
            mode = ("speech", "ocr")
        if temporal:
            found = self.rank(query[temporal.end() :], mode, 5)
        else:
            found = self.rank(query, mode, 5)
        if visual and self.visual:
            candidate_frames = self.rank(question, ("frame",))
            if candidate_frames:
                return Answer(
                    mode="experimental CLIP",
                    status="candidates",
                    message="Visual answer unavailable. Inspect these exploratory frame matches.",
                    citations=[cite(item) for item in candidate_frames],
                )
        if not found:
            return Answer(
                mode=" + ".join(mode),
                status="abstain",
                message="No matching indexed evidence was found.",
                citations=[],
            )
        if visual:
            ids = {item.frame for item in found if item.frame}
            return Answer(
                mode="OCR-linked frames",
                status="candidates",
                message="Visual answer unavailable. Inspect these OCR-linked excerpts and frames.",
                citations=[cite(item) for item in found[:3]]
                + [cite(item) for item in self.frames if item.frame in ids][:3],
            )
        if temporal:
            anchor = found[0]
            if sum(abs(item.start - anchor.start) > 4 for item in found) > 0:
                return Answer(
                    mode="temporal excerpts",
                    status="abstain",
                    message="The referenced event has multiple possible matches.",
                    citations=[cite(item) for item in found[:3]],
                )
            pool = [item for source in mode for item in self.indexes[source].items if item.id != anchor.id]
            if temporal[0] == "before":
                nearby = sorted(
                    (item for item in pool if item.end <= anchor.start and anchor.start - item.end <= 20),
                    key=lambda item: -item.end,
                )
            else:
                nearby = sorted(
                    (item for item in pool if item.start >= anchor.end and item.start - anchor.end <= 20),
                    key=lambda item: item.start,
                )
            return Answer(
                mode="temporal excerpts",
                status="evidence" if nearby else "abstain",
                message="Event anchor followed by nearby evidence."
                if nearby
                else "The event matched, but no indexed excerpt was found on that side.",
                citations=[cite(anchor)] + [cite(item) for item in nearby[:2]],
            )
        if re.search(r"\b(while|during)\b", query):
            for anchor in found:
                aligned = [
                    item
                    for index in self.indexes.values()
                    for item in index.items
                    if item.modality != anchor.modality
                    and item.start <= anchor.end + 2
                    and item.end >= anchor.start - 2
                ]
                if aligned:
                    aligned.sort(key=lambda item: abs(item.start - anchor.start))
                    return Answer(
                        mode="speech + OCR temporal neighborhood",
                        status="evidence",
                        message="Excerpts within two seconds of the match.",
                        citations=[cite(anchor), cite(aligned[0])],
                    )
            return Answer(
                mode="speech + OCR",
                status="abstain",
                message="No matching evidence pair was found in the sampled timeline.",
                citations=[cite(found[0])],
            )
        return Answer(
            mode=" + ".join(mode),
            status="evidence",
            message="Matching source excerpts.",
            citations=[cite(item) for item in found[:3]],
        )


def words(text: str) -> set[str]:
    return set(TOKENS.findall(text.casefold())) - STOP


def chapters(evidence: list[Evidence], shots: list[float], duration: float) -> list[Chapter]:
    text = sorted((item for item in evidence if item.text), key=lambda item: item.start)
    boundaries = [0.0]
    previous = None
    for current in text:
        if previous is not None and current.start - boundaries[-1] >= 8:
            old, new = words(previous.text), words(current.text)
            change = len(old & new) / max(len(old | new), 1) < 0.12
            cut = any(abs(current.start - shot) <= 1.5 for shot in shots)
            if change and (cut or current.start - previous.end > 6):
                boundaries.append(current.start)
        previous = current
    complete = [0.0]
    for end in boundaries[1:] + [duration]:
        while end - complete[-1] > 90:
            complete.append(complete[-1] + 90)
        if end > complete[-1]:
            complete.append(end)
    result = []
    for start, end in itertools.pairwise(complete):
        group = [item for item in text if start <= item.start < end]
        title = group[0].text.splitlines()[0][:80] if group else "Video interval"
        result.append(
            Chapter(start=start, end=end, title=title, evidence_ids=[item.id for item in group[:3]])
        )
    return result


def summary(evidence: list[Evidence], sections: list[Chapter]) -> tuple[list, list]:
    indexed = {item.id: item for item in evidence}
    highlights = [cite(indexed[key]) for section in sections for key in section.evidence_ids[:3]]
    if not highlights:
        return [], []
    positions = np.linspace(0, len(highlights) - 1, min(5, len(highlights)), dtype=int)
    return [highlights[position] for position in positions], highlights


def validate_answer(report: Report, answer: Answer) -> Answer:
    sources = {item.id: cite(item) for item in report.evidence}
    if any(sources.get(citation.id) != citation for citation in answer.citations):
        raise ValueError("Answer citation is outside this video's evidence")
    return answer
