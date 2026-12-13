from excelrag.features.evaluate.eval.pipeline import PipelineResult, User

STUB_NOTE = (
    "Stub pipeline: it returns no evidence and always declines. "
    "These numbers are not a system result. They show that the runner and the report work."
)


async def stub_pipeline(question: str, user: User) -> PipelineResult:
    return PipelineResult(declined=True)
