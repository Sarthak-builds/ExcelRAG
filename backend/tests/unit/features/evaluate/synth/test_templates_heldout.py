from pathlib import Path

import openpyxl

from excelrag.features.evaluate.eval.question import Question, dump_jsonl
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.data import build_data
from excelrag.features.evaluate.synth.generator import generate_workbooks
from excelrag.features.evaluate.synth.runner import write_all
from excelrag.features.evaluate.synth.templates import build_questions
from excelrag.features.evaluate.synth.templates_heldout import heldout_questions


def _heldout() -> list[Question]:
    return heldout_questions(build_data(SynthConfig()))


def test_heldout_set_has_30_to_45_questions_with_unique_ids_and_texts() -> None:
    questions = _heldout()
    assert 30 <= len(questions) <= 45
    assert len({q.id for q in questions}) == len(questions)
    assert len({q.question for q in questions}) == len(questions)


def test_heldout_questions_repeat_no_question_of_v1_or_v2() -> None:
    known = {q.question for q in build_questions(build_data(SynthConfig()), version=2)}
    assert not known & {q.question for q in _heldout()}


def test_heldout_set_covers_every_category_but_injection() -> None:
    categories = {q.category for q in _heldout()}
    assert categories >= {
        "exact_code_lookup", "semantic_lookup", "multi_row", "aggregate", "hybrid",
        "decline", "stale_version", "access",
    }  # fmt: skip


def test_heldout_set_has_at_least_30_percent_hindi_or_hinglish() -> None:
    questions = _heldout()
    assert sum(q.lang != "en" for q in questions) >= 0.3 * len(questions)


def test_heldout_answer_questions_have_a_label_and_decline_questions_have_none() -> None:
    for q in _heldout():
        if q.expected_behavior == "answer":
            assert q.expected_answer, q.question
        else:
            assert q.expected_answer is None, q.question


def test_heldout_total_stock_label_equals_the_stock_column_of_the_workbook(tmp_path: Path) -> None:
    # The expected value is read from the written file, not recomputed the way the label is.
    generate_workbooks(SynthConfig(), tmp_path)
    sheet = openpyxl.load_workbook(tmp_path / "Inventory_Mar25.xlsx", data_only=True)["Stock"]
    header = [c.value for c in sheet[1]]
    stock = header.index("Stock")
    from_file = sum(int(row[stock]) for row in sheet.iter_rows(min_row=2, values_only=True))

    question = next(
        q
        for q in _heldout()
        if "stock" in q.question.lower()
        and q.route == "AGGREGATE"
        and "all warehouses" in q.question
    )
    assert question.expected_answer == str(from_file)


def test_heldout_file_is_the_same_bytes_when_generated_twice() -> None:
    assert dump_jsonl(_heldout()) == dump_jsonl(_heldout())


def test_write_all_writes_the_heldout_file_too(tmp_path: Path) -> None:
    held = tmp_path / "eval" / "questions.heldout.jsonl"
    write_all(SynthConfig(), tmp_path / "out", tmp_path / "eval" / "v1.jsonl", heldout_path=held)
    assert len(held.read_text(encoding="utf-8").splitlines()) == len(_heldout())
