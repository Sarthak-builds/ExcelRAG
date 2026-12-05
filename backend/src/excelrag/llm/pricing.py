import tomllib
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel

from excelrag.llm.base import Usage

_FILE = Path(__file__).parent / "pricing.toml"
_MILLION = Decimal(1_000_000)


class ModelPrice(BaseModel):
    input_per_mtok: Decimal  # USD per million input tokens
    output_per_mtok: Decimal


class Pricing(BaseModel):
    source: str  # the official page the prices were read from
    checked: str
    models: dict[str, ModelPrice]

    def cost_usd(self, model: str, usage: Usage) -> Decimal | None:
        """Cost of one call, or None when the model has no price (shown as "unknown")."""
        price = self.models.get(model)
        if price is None:
            return None
        return (
            Decimal(usage.input_tokens) * price.input_per_mtok
            + Decimal(usage.output_tokens) * price.output_per_mtok
        ) / _MILLION


def load_pricing(path: Path = _FILE) -> Pricing:
    return Pricing.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))
