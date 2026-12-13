import random
from collections.abc import Callable, Sequence

from pydantic import BaseModel

from excelrag.features.evaluate.eval.metrics.answer import decline_scores

# Sweeps (spec 07, 7.6). One place that picks a value on a train split and reports it on a
# held-out split, so a number is never tuned and judged on the same questions.


class Split(BaseModel):
    train: list[str]
    held_out: list[str]


class Scored(BaseModel):
    """One question for the τ sweep: the best source score and whether it should decline."""

    id: str
    top_score: float
    expected_decline: bool


class ThresholdResult(BaseModel):
    threshold: float
    train_f1: float
    held_out_f1: float


def split_ids(ids: Sequence[str], held_out_share: float = 0.3, seed: int = 7) -> Split:
    """Seeded split: the same ids and seed always give the same two lists."""
    ordered = sorted(ids)
    random.Random(seed).shuffle(ordered)  # noqa: S311  (a repeatable split, not security)
    cut = max(1, round(len(ordered) * held_out_share))
    return Split(train=sorted(ordered[cut:]), held_out=sorted(ordered[:cut]))


def _f1_at(rows: Sequence[Scored], threshold: float) -> float:
    pairs = [(r.expected_decline, r.top_score < threshold) for r in rows]
    return decline_scores(pairs).f1 or 0.0


def choose_threshold(
    rows: Sequence[Scored], candidates: Sequence[float], split: Split
) -> ThresholdResult:
    """The candidate with the best decline F1 on train (ties: the lower τ, which declines less).
    Held-out F1 is reported for it and never used to choose."""
    by_id = {r.id: r for r in rows}
    train = [by_id[i] for i in split.train if i in by_id]
    held = [by_id[i] for i in split.held_out if i in by_id]
    best = max(sorted(candidates), key=lambda t: _f1_at(train, t))
    return ThresholdResult(
        threshold=best, train_f1=_f1_at(train, best), held_out_f1=_f1_at(held, best)
    )


def sweep[C](configs: Sequence[C], run: Callable[[C], dict[str, float]]) -> list[dict[str, object]]:
    """Run each config and return one table (a list of rows: the config plus its metrics)."""
    return [{"config": config, **run(config)} for config in configs]
