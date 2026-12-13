from collections import Counter
from pathlib import Path

from openpyxl import load_workbook

from excelrag.features.evaluate.eval.question import Question, dump_jsonl
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.data import build_data
from excelrag.features.evaluate.synth.generator import generate_workbooks
from excelrag.features.evaluate.synth.runner import write_all
from excelrag.features.evaluate.synth.templates import build_questions


def test_every_question_validates_against_schema() -> None:
    questions = build_questions(build_data(SynthConfig()))

    lines = dump_jsonl(questions).splitlines()

    parsed = [Question.model_validate_json(line) for line in lines]
    assert parsed == questions
    assert len({q.id for q in parsed}) == len(parsed)


def test_needed_evidence_points_to_existing_rows(tmp_path: Path) -> None:
    config = SynthConfig()
    questions = build_questions(build_data(config))
    generate_workbooks(config, tmp_path)

    for question in questions:
        for ref in question.needed_evidence:
            sheet = load_workbook(tmp_path / ref.workbook)[ref.sheet]
            assert 2 <= ref.row_start <= ref.row_end <= sheet.max_row, question.id


def test_category_counts_match_plan() -> None:
    questions = build_questions(build_data(SynthConfig()))

    counts = Counter(q.category for q in questions)

    assert counts == {
        "exact_code_lookup": 6,
        "semantic_lookup": 4,
        "multi_row": 3,
        "aggregate": 7,
        "hybrid": 2,
        "decline": 3,
        "stale_version": 2,
        "access": 2,
        "injection": 1,
    }


def test_about_30_percent_of_questions_are_hindi_or_hinglish() -> None:
    questions = build_questions(build_data(SynthConfig()))

    assert sum(q.lang != "en" for q in questions) == 9


def test_write_all_writes_workbooks_and_question_file(tmp_path: Path) -> None:
    questions_path = tmp_path / "eval" / "questions.v1.jsonl"

    write_all(SynthConfig(), tmp_path / "out", questions_path)

    assert (tmp_path / "out" / "GST_Sales_FY24-25.xlsx").exists()
    lines = questions_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 30
    assert "वाउचर" in lines[5]  # Hindi stays readable in the file


def test_list_answers_are_separated_by_semicolons_when_the_question_expects_a_list() -> None:
    # `answer_matches` splits a list on ";". A comma list is read as one item and never matches.
    questions = build_questions(build_data(SynthConfig()))

    lists = [q for q in questions if q.answer_type == "list"]
    assert lists
    assert all("," not in (q.expected_answer or "") for q in lists)


def test_answer_with_several_values_is_typed_list_when_values_are_separated_by_semicolons() -> None:
    # "text" is a plain contains-check, so "3137; 48495" would never match a normal answer.
    questions = build_questions(build_data(SynthConfig()))

    several = [q for q in questions if ";" in (q.expected_answer or "")]
    assert several
    assert all(q.answer_type == "list" for q in several)
