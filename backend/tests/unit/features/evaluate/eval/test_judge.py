import json

import pytest

from excelrag.features.evaluate.eval.judge import JudgeMetric, cohens_kappa, judge, trusted_metrics
from excelrag.llm.fake import FakeLLM


def _reply(score: int) -> str:
    return json.dumps({"score": score, "reason": "r"})


@pytest.mark.parametrize("metric", ["context_relevance", "groundedness", "answer_relevance"])
async def test_judge_returns_the_model_score_for_each_metric(metric: JudgeMetric) -> None:
    verdict = await judge(FakeLLM([_reply(1)]), metric, "q", "answer", ["source text"])
    assert verdict.score == 1


async def test_judge_prompt_holds_question_answer_and_sources_but_not_the_other_metrics() -> None:
    seen: list[str] = []

    class Spy(FakeLLM):
        async def complete(self, messages, schema=None):  # type: ignore[no-untyped-def]
            seen.append("\n".join(m.content for m in messages))
            return await super().complete(messages, schema)

    await judge(
        Spy([_reply(0)]), "groundedness", "What is the stock?", "It is 5", ["Row 2: stock 5"]
    )
    assert "What is the stock?" in seen[0]
    assert "It is 5" in seen[0]
    assert "Row 2: stock 5" in seen[0]
    assert "answer_relevance" not in seen[0]


async def test_judge_raises_when_the_reply_is_not_a_verdict() -> None:
    from excelrag.core.errors import InvalidAnswerError

    with pytest.raises(InvalidAnswerError):
        await judge(FakeLLM(["no idea"]), "groundedness", "q", "a", ["s"])


def test_kappa_is_one_when_judge_and_human_always_agree() -> None:
    assert cohens_kappa([1, 0, 1, 0], [1, 0, 1, 0]) == pytest.approx(1.0)


def test_kappa_is_zero_when_agreement_is_only_by_chance() -> None:
    assert cohens_kappa([1, 1, 0, 0], [1, 0, 1, 0]) == pytest.approx(0.0)


def test_kappa_is_negative_when_judge_and_human_always_disagree() -> None:
    assert cohens_kappa([1, 0, 1, 0], [0, 1, 0, 1]) == pytest.approx(-1.0)


def test_kappa_is_none_when_a_label_set_has_one_value_only() -> None:
    assert cohens_kappa([1, 1, 1], [1, 1, 1]) is None


def test_only_metrics_with_kappa_at_least_point_six_are_trusted() -> None:
    kappas = {"groundedness": 0.71, "context_relevance": 0.59, "answer_relevance": None}
    assert trusted_metrics(kappas) == ["groundedness"]
