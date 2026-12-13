from collections import Counter
from pathlib import Path

from excelrag.features.evaluate.eval.question import dump_jsonl
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.data import build_data
from excelrag.features.evaluate.synth.runner import write_all
from excelrag.features.evaluate.synth.templates import build_questions


def _v2() -> list:  # type: ignore[type-arg]
    return build_questions(build_data(SynthConfig()), version=2)


def test_v2_has_at_least_150_questions_with_unique_ids_and_texts() -> None:
    questions = _v2()
    assert len(questions) >= 150
    assert len({q.id for q in questions}) == len(questions)
    assert len({q.question for q in questions}) == len(questions)


def test_v2_starts_with_the_v1_questions_unchanged() -> None:
    data = build_data(SynthConfig())
    assert build_questions(data, version=2)[:30] == build_questions(data, version=1)


def test_v2_has_at_least_30_percent_hindi_or_hinglish() -> None:
    questions = _v2()
    assert sum(q.lang != "en" for q in questions) / len(questions) >= 0.30


def test_v2_covers_every_category_and_the_traps() -> None:
    questions = _v2()
    counts = Counter(q.category for q in questions)
    assert set(counts) == {
        "exact_code_lookup", "semantic_lookup", "multi_row", "aggregate", "hybrid",
        "decline", "stale_version", "access", "injection",
    }  # fmt: skip
    assert counts["decline"] >= 15
    assert counts["aggregate"] >= 20


def test_v2_evidence_rows_exist_in_the_workbooks() -> None:
    config = SynthConfig()
    limits = {
        "v2/GST_Sales_FY24-25.xlsx": config.invoices + 1,
        "Inventory_Mar25.xlsx": config.skus + 1,
    }
    for q in _v2():
        for ref in q.needed_evidence:
            assert ref.row_start >= 2
            if ref.workbook in limits:
                assert ref.row_end <= limits[ref.workbook]


def test_v2_answer_questions_have_an_expected_answer_and_decline_questions_have_none() -> None:
    for q in _v2():
        if q.category == "decline":
            assert q.expected_answer is None
        elif q.expected_behavior == "answer":
            assert q.expected_answer


def test_v2_file_is_the_same_bytes_when_generated_twice() -> None:
    data = build_data(SynthConfig())
    assert dump_jsonl(build_questions(data, version=2)) == dump_jsonl(
        build_questions(data, version=2)
    )


def test_write_all_writes_the_v2_file_too(tmp_path: Path) -> None:
    v1, v2 = tmp_path / "eval" / "questions.v1.jsonl", tmp_path / "eval" / "questions.v2.jsonl"
    write_all(SynthConfig(), tmp_path / "out", v1, v2)
    assert len(v1.read_text(encoding="utf-8").splitlines()) == 30
    assert len(v2.read_text(encoding="utf-8").splitlines()) >= 150
