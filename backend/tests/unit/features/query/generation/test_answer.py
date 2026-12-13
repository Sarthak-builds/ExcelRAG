import pytest

from excelrag.core.errors import InvalidAnswerError
from excelrag.features.query.generation.answer import Answer, parse_answer
from excelrag.llm.base import LLMResult

GOOD = (
    '{"answer": "Total is ₹1,41,600.00 [S1]", "claims": [{"text": "Total", "sources": ["S1"], '
    '"values": ["₹1,41,600.00"]}], "declined": false, "decline_reason": null}'
)


def test_parse_answer_reads_json_data_when_schema_was_used() -> None:
    answer = parse_answer(LLMResult(json_data={"answer": "x", "claims": [], "declined": True,
                                               "decline_reason": "no data"}))  # fmt: skip
    assert answer.declined is True


def test_parse_answer_reads_text_json_when_reply_has_a_code_fence() -> None:
    answer = parse_answer(LLMResult(text=f"```json\n{GOOD}\n```"))
    assert answer.claims[0].values == ["₹1,41,600.00"]


def test_parse_answer_raises_when_reply_is_not_json() -> None:
    with pytest.raises(InvalidAnswerError):
        parse_answer(LLMResult(text="I think it is 5"))


def test_parse_answer_raises_when_required_field_is_missing() -> None:
    with pytest.raises(InvalidAnswerError):
        parse_answer(LLMResult(json_data={"claims": []}))


def test_answer_needs_a_reason_when_declined() -> None:
    with pytest.raises(ValueError, match="reason"):
        Answer(answer="", claims=[], declined=True, decline_reason=None)
