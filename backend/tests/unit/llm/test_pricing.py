from decimal import Decimal

from excelrag.llm.base import Usage
from excelrag.llm.pricing import Pricing, load_pricing

PRICING = Pricing.model_validate(
    {"source": "x", "checked": "2026-12-05",
     "models": {"m": {"input_per_mtok": "2", "output_per_mtok": "10"}}}
)  # fmt: skip


def test_cost_is_computed_from_tokens_when_model_has_a_price() -> None:
    cost = PRICING.cost_usd("m", Usage(input_tokens=500_000, output_tokens=100_000))
    assert cost == Decimal("2.00")  # 0.5 M * 2 + 0.1 M * 10


def test_cost_is_unknown_when_model_has_no_price() -> None:
    assert PRICING.cost_usd("other", Usage(input_tokens=10, output_tokens=10)) is None


def test_packaged_price_file_has_source_and_date() -> None:
    pricing = load_pricing()
    assert pricing.source.startswith("https://")
    assert pricing.models  # at least the default model
