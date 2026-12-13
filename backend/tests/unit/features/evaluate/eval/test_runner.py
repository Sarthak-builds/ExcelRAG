from excelrag.features.evaluate.eval.pipeline import PipelineResult, User
from excelrag.features.evaluate.eval.runner import run_eval
from tests.unit.features.evaluate.eval.builders import make_question


class RecordingPipeline:
    """Our own fake: remembers every call, so a test can check how the runner calls us."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str]]] = []

    async def __call__(self, text: str, user: User) -> PipelineResult:
        self.calls.append((text, user.groups))
        return PipelineResult()


async def test_runner_calls_pipeline_once_per_question_with_user_groups() -> None:
    pipeline = RecordingPipeline()
    questions = [make_question("q1", ["finance"]), make_question("q2", ["hr", "finance"])]

    runs = await run_eval(pipeline, questions)

    assert pipeline.calls == [("question q1", ["finance"]), ("question q2", ["hr", "finance"])]
    assert [r.question.id for r in runs] == ["q1", "q2"]


def test_cli_reads_the_heldout_flag_when_it_is_given() -> None:
    from excelrag.features.evaluate.eval.__main__ import _parse

    assert _parse(["--ablation", "A4", "--heldout"]).heldout is True
    assert _parse(["--ablation", "A4"]).heldout is False
