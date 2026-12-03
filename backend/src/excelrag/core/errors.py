class ExcelRagError(Exception):
    """Base class for every error this app raises on purpose."""


class FakeScriptExhaustedError(ExcelRagError):
    """A test asked `FakeLLM` for more replies than the test scripted."""


class InvalidNumberError(ExcelRagError):
    """Cell text is not a number we can read. We never guess a value."""
