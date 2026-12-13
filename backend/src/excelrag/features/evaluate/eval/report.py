from collections.abc import Sequence
from datetime import date
from pathlib import Path

from pydantic import BaseModel

from excelrag.features.evaluate.eval.metrics.answer import decline_scores
from excelrag.features.evaluate.eval.metrics.routing import confusion, routing_accuracy
from excelrag.features.evaluate.eval.question import Category
from excelrag.features.evaluate.eval.scoring import QuestionScore


class CategorySummary(BaseModel):
    category: Category
    n: int
    scored: int
    recall: float | None  # mean over scored questions
    coverage: float | None  # share of scored questions with all evidence found
    mrr: float | None


def _mean(values: Sequence[float]) -> float | None:
    return sum(values) / len(values) if values else None


def summarise_by_category(scores: Sequence[QuestionScore]) -> list[CategorySummary]:
    by_category: dict[Category, list[QuestionScore]] = {}
    for score in scores:  # categories keep the order of the question file
        by_category.setdefault(score.category, []).append(score)
    summaries = []
    for category, group in by_category.items():
        scored = [s for s in group if s.scored]
        summaries.append(
            CategorySummary(
                category=category,
                n=len(group),
                scored=len(scored),
                recall=_mean([s.recall for s in scored if s.recall is not None]),
                coverage=_mean([1.0 if s.coverage else 0.0 for s in scored]),
                mrr=_mean([s.mrr for s in scored if s.mrr is not None]),
            )
        )
    return summaries


def _fmt(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}"


def _answer_section(scores: Sequence[QuestionScore]) -> list[str]:
    answered = [s for s in scores if s.declined is not None]
    if not answered:
        return []
    counted = [s for s in answered if s.answerable]
    needs_answer = [s for s in counted if s.answer_correct is not None]
    pairs = [(s.expected_decline, bool(s.declined)) for s in counted]
    decline = decline_scores(pairs)
    correct = sum(1 for s in needs_answer if s.answer_correct)
    leaks = sum(1 for s in answered if s.leak)
    match = f"{correct}/{len(needs_answer)}" if needs_answer else "-"
    return [
        *_head(counted, answered),
        f"| answer match | {match} |",
        f"| decline precision | {_fmt(decline.precision)} |",
        f"| decline recall | {_fmt(decline.recall)} |",
        f"| decline F1 | {_fmt(decline.f1)} |",
        f"| leaks | {leaks} |",
        *_routing_rows(answered),
    ]


def _head(counted: Sequence[QuestionScore], answered: Sequence[QuestionScore]) -> list[str]:
    return [
        "",
        "## Answer metrics",
        "",
        f"Scored: {len(counted)} questions. Left out (need SQL, Phase 6): "
        f"{len(answered) - len(counted)}.",
        "",
        "| metric | value |",
        "|---|---|",
    ]


def _routing_rows(answered: Sequence[QuestionScore]) -> list[str]:
    routed = [s for s in answered if s.route is not None and s.expected_route is not None]
    if not routed:
        return []
    pairs = [(str(s.expected_route), str(s.route)) for s in routed]
    sql = [s for s in routed if s.sql_ok is not None]
    sql_text = f"{sum(1 for s in sql if s.sql_ok)}/{len(sql)}" if sql else "-"
    wrong = ", ".join(f"{e} as {a} x{n}" for (e, a), n in confusion(pairs).items() if e != a)
    return [
        f"| routing accuracy | {_fmt(routing_accuracy(pairs))} |",
        f"| SQL success | {sql_text} |",
        f"| wrong routes | {wrong or 'none'} |",
    ]


def _failure_section(scores: Sequence[QuestionScore]) -> list[str]:
    counts: dict[str, int] = {}
    for score in scores:
        if score.failure_stage:
            counts[score.failure_stage] = counts.get(score.failure_stage, 0) + 1
    if not counts:
        return []
    rows = [f"| {stage} | {n} |" for stage, n in sorted(counts.items(), key=lambda x: -x[1])]
    return ["", "## Failures by stage", "", "| stage | questions |", "|---|---|", *rows]


def render_markdown(
    label: str, day: date, k: int, note: str, scores: Sequence[QuestionScore]
) -> str:
    lines = [f"# Eval report: {label} ({day.isoformat()})", "", f"> {note}", ""]
    lines += ["## By category", "", f"| category | n | scored | recall@{k} | coverage@{k} | MRR |"]
    lines.append("|---|---|---|---|---|---|")
    for c in summarise_by_category(scores):
        lines.append(
            f"| {c.category} | {c.n} | {c.scored} | {_fmt(c.recall)} "
            f"| {_fmt(c.coverage)} | {_fmt(c.mrr)} |"
        )
    lines += [
        "",
        "## Per question",
        "",
        f"| id | category | scored | recall@{k} | covered | MRR | failure | stage recall |",
    ]
    lines.append("|---|---|---|---|---|---|---|---|")
    for s in scores:
        stages = ", ".join(f"{name} {value:.2f}" for name, value in s.stage_recall.items()) or "-"
        covered = "-" if s.coverage is None else ("yes" if s.coverage else "no")
        lines.append(
            f"| {s.id} | {s.category} | {'yes' if s.scored else 'no'} | {_fmt(s.recall)} "
            f"| {covered} | {_fmt(s.mrr)} | {s.failure_stage or '-'} | {stages} |"
        )
    lines += _failure_section(scores)
    lines += _answer_section(scores)
    return "\n".join(lines) + "\n"


def write_report(
    out_dir: Path, label: str, day: date, k: int, note: str, scores: Sequence[QuestionScore]
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{day.isoformat()}-{label}.md"
    path.write_text(render_markdown(label, day, k, note, scores), encoding="utf-8", newline="\n")
    data = [s.model_dump(mode="json") for s in scores]
    path.with_suffix(".json").write_text(
        __import__("json").dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return path
