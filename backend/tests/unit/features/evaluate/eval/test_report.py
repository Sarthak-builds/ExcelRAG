from excelrag.features.evaluate.eval.report import summarise_by_category
from excelrag.features.evaluate.eval.scoring import QuestionScore


def test_report_groups_metrics_by_category() -> None:
    scores = [
        QuestionScore(
            id="a", category="exact_code_lookup", scored=True, recall=1.0, coverage=True, mrr=1.0
        ),
        QuestionScore(
            id="b", category="exact_code_lookup", scored=True, recall=0.5, coverage=False, mrr=0.5
        ),
        QuestionScore(id="c", category="aggregate", scored=False),
    ]

    rows = {row.category: row for row in summarise_by_category(scores)}

    lookup = rows["exact_code_lookup"]
    assert (lookup.n, lookup.scored) == (2, 2)
    assert (lookup.recall, lookup.coverage, lookup.mrr) == (0.75, 0.5, 0.75)
    aggregate = rows["aggregate"]
    assert (aggregate.n, aggregate.scored, aggregate.recall) == (1, 0, None)
