import pytest
from pydantic import ValidationError

from videoiq.pipeline import evidence
from videoiq.retrieval import Retrieval, chapters, summary, validate_answer
from videoiq.schema import Answer, Report, cite


def make_report():
    items = [
        evidence("v", "speech", 1, 3, "imported", "Gradient descent updates parameters."),
        evidence("v", "ocr", 1.5, 1.5, "OCR", "STEP SIZE 0.05", "frame-0000.jpg"),
        evidence("v", "ocr", 10, 10, "OCR", "END REVIEW", "frame-0001.jpg"),
    ]
    sections = chapters(items, [0.0, 10.0], 15.0)
    overview, highlights = summary(items, sections)
    return Report(
        video_id="v",
        duration=15.0,
        evidence=items,
        shots=[0.0, 10.0],
        chapters=sections,
        overview=overview,
        highlights=highlights,
        limitations=[],
        seconds={},
        peak_rss_bytes=0,
    )


def test_vectorizer_and_modalities():
    report = make_report()
    index = Retrieval(report.evidence)
    assert index.rank("gradient")[0].modality == "speech"
    assert index.rank("size", ("speech",)) == []
    assert index.rank("size", ("ocr",))[0].text == "STEP SIZE 0.05"
    assert index.rank("the") == []
    assert Retrieval([]).rank("gradient") == []


def test_alignment_and_abstention():
    report = make_report()
    index = Retrieval(report.evidence)
    combined = index.ask("What size was displayed while discussing gradient descent?")
    assert {item.modality for item in combined.citations} == {"speech", "ocr"}
    assert validate_answer(report, combined) is combined
    assert index.ask("Where is the mahogany piano?").status == "abstain"
    assert index.ask("What color is the step size?").status == "candidates"
    assert index.ask("What was visible after size?").citations[-1].excerpt == "END REVIEW"


@pytest.mark.parametrize("field,value", [("video_id", "other"), ("start", 2.0), ("excerpt", "invented")])
def test_fabricated_citations(field, value):
    report = make_report()
    forged = cite(report.evidence[0]).model_copy(update={field: value})
    answer = Answer(mode="test", status="evidence", message="", citations=[forged])
    with pytest.raises(ValueError):
        validate_answer(report, answer)
    values = report.model_dump()
    values["overview"] = [forged.model_dump()]
    with pytest.raises(ValidationError):
        Report.model_validate(values)


def test_invalid_evidence_timestamps():
    with pytest.raises(ValidationError):
        evidence("v", "speech", 2, 1, "imported", "Bad")
    values = make_report().model_dump()
    values["duration"] = 3.0
    with pytest.raises(ValidationError):
        Report.model_validate(values)


def test_visible_temporal_answer_excludes_intervening_speech():
    items = [
        evidence("v", "ocr", 1, 1, "OCR", "DOOR OPEN", frame="a.jpg"),
        evidence("v", "speech", 2, 3, "imported", "The system is idle."),
        evidence("v", "ocr", 5, 5, "OCR", "LOCK ENGAGED", frame="b.jpg"),
    ]
    answer = Retrieval(items).ask("What was visible after DOOR OPEN?")
    assert [item.excerpt for item in answer.citations] == ["DOOR OPEN", "LOCK ENGAGED"]
