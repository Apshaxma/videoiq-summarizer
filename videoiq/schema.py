from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Modality = Literal["speech", "ocr", "frame"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Metadata(StrictModel):
    duration: float = Field(gt=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fps: float = Field(gt=0)
    container: str
    video_codec: str
    audio_codec: str | None
    origin: float
    rotation: int
    variable_rate: bool


class Evidence(StrictModel):
    id: str
    video_id: str
    modality: Modality
    start: float = Field(ge=0)
    end: float = Field(ge=0)
    text: str = ""
    frame: str | None = None
    provider: str
    details: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def interval(self):
        if self.end < self.start or (self.modality == "frame" and self.frame is None):
            raise ValueError("Invalid evidence interval or frame")
        return self


class Chapter(StrictModel):
    start: float
    end: float
    title: str
    evidence_ids: list[str]


class Citation(StrictModel):
    id: str
    video_id: str
    modality: Modality
    start: float
    end: float
    excerpt: str


class Report(StrictModel):
    video_id: str
    duration: float
    evidence: list[Evidence]
    shots: list[float]
    chapters: list[Chapter]
    overview: list[Citation]
    highlights: list[Citation]
    limitations: list[str]
    seconds: dict[str, float]
    peak_rss_bytes: int

    @model_validator(mode="after")
    def verify(self):
        records = {item.id: item for item in self.evidence}
        if len(records) != len(self.evidence) or any(
            item.video_id != self.video_id or item.end > self.duration for item in self.evidence
        ):
            raise ValueError("Evidence is duplicated or outside this video")
        for citation in self.overview + self.highlights:
            item = records.get(citation.id)
            if item is None or citation != cite(item):
                raise ValueError("Citation does not resolve to its original evidence")
        for chapter in self.chapters:
            if not 0 <= chapter.start < chapter.end <= self.duration or any(
                key not in records or not chapter.start <= records[key].start < chapter.end
                for key in chapter.evidence_ids
            ):
                raise ValueError("Invalid chapter evidence")
        return self


class Question(StrictModel):
    question: str = Field(min_length=2, max_length=500)


class Answer(StrictModel):
    mode: str
    status: Literal["evidence", "abstain", "candidates"]
    message: str
    citations: list[Citation]


def cite(item: Evidence) -> Citation:
    return Citation(
        id=item.id,
        video_id=item.video_id,
        modality=item.modality,
        start=item.start,
        end=item.end,
        excerpt=item.text,
    )
