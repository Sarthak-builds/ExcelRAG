"""LLM middleware. Each class wraps an `LLMClient` and is itself an `LLMClient` (decorator
pattern), so they stack in any order. `stack.py` is the one place that fixes the order."""
