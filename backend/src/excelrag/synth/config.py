from pydantic import BaseModel, ConfigDict


class SynthConfig(BaseModel):
    """Everything that changes what the generator writes. Same config, same bytes."""

    model_config = ConfigDict(frozen=True)

    seed: int = 42
    invoices: int = 200
