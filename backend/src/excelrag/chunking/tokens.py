from typing import Protocol


class TokenCounter(Protocol):
    """Counts the tokens of the embedding model. Behind a Protocol so unit tests need no model."""

    def count(self, text: str) -> int: ...


class WhitespaceCounter:
    """Test double: one token per word."""

    def count(self, text: str) -> int:
        return len(text.split())


class HfTokenCounter:
    """The real count, from the tokenizer file of a Hugging Face model (a small download)."""

    def __init__(self, model_name: str) -> None:
        from tokenizers import Tokenizer

        self._tokenizer = Tokenizer.from_pretrained(model_name)

    def count(self, text: str) -> int:
        return len(self._tokenizer.encode(text, add_special_tokens=False).ids)
