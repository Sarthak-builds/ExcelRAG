class ExcelRagError(Exception):
    """Base class for every error this app raises on purpose."""


class FakeScriptExhaustedError(ExcelRagError):
    """A test asked `FakeLLM` for more replies than the test scripted."""


class InvalidNumberError(ExcelRagError):
    """Cell text is not a number we can read. We never guess a value."""


class InvalidDateError(ExcelRagError):
    """Cell text is not a date or a period we can read. We never guess a value."""


class InvalidIdentifierError(ExcelRagError):
    """Text is not a valid GSTIN, PAN or HSN code."""


class FileRejectedError(ExcelRagError):
    """An uploaded file broke a safety rule. The API answers HTTP 413 or 415 (later phases)."""


class FileTooLargeError(FileRejectedError):
    """The file is larger than the limit."""


class ZipBombError(FileRejectedError):
    """The file would unpack to far more data than its size on disk."""


class TooManySheetsError(FileRejectedError):
    """The workbook has more sheets than the limit."""


class TooManyCellsError(FileRejectedError):
    """A sheet has more cells than the limit."""


class UnsupportedFileError(FileRejectedError):
    """The extension is not allowed, or the content does not match the extension."""


class TenantMismatchError(ExcelRagError):
    """A write tried to put data of one tenant under another tenant's workbook."""


class WorkbookNotFoundError(ExcelRagError):
    """No workbook has this id."""


class InvalidTokenError(ExcelRagError):
    """The bearer token is missing, bad, or expired. The API answers HTTP 401."""


class ForbiddenGroupsError(ExcelRagError):
    """The upload asked for access groups the user does not belong to. The API answers 403."""


class LLMError(ExcelRagError):
    """The language-model service failed (network, limit, bad request)."""


class GraphStateError(ExcelRagError):
    """A graph node ran without the state it needs. This is a bug in the graph, not user input."""


class ModelLimitError(LLMError):
    """A call budget (calls or tokens) is used up. Retrying does not help."""


class UploadDisabledError(ExcelRagError):
    """Uploads are switched off (public demo mode)."""


class GuestsDisabledError(ExcelRagError):
    """Guest sessions exist only in the public demo (demo mode)."""


class GuestLimitError(ExcelRagError):
    """A guest used up an allowance (files). Retrying does not help until old files expire."""


class NameTakenError(ExcelRagError):
    """A file name is already used by a public sample workbook."""


class RateLimitedError(ExcelRagError):
    """A caller made too many calls in a short time. Retrying later helps."""


class GuardrailError(ExcelRagError):
    """A guardrail refused the prompt or the model reply."""


class ReviewDeniedError(ExcelRagError):
    """A high-risk call needs a human approval and did not get it."""


class InvalidAnswerError(ExcelRagError):
    """The model reply is not the JSON answer we asked for."""


class ReplayMissError(ExcelRagError):
    """The eval replay file has no recorded reply for this prompt. Run the eval with `--live`."""


class SqlRejectedError(ExcelRagError):
    """The SQL guard refused a statement. Nothing was run."""


class SqlExecutionError(ExcelRagError):
    """The SQL was allowed but failed, or hit a limit (time, rows, memory)."""


class SqlGenerationError(ExcelRagError):
    """The model could not give SQL that passes the guard and runs, after one repair."""


class ThreadNotFoundError(ExcelRagError):
    """No such thread for this user. The same error covers "unknown" and "someone else's",
    so a caller cannot find out which thread ids exist."""


class PreferenceRejectedError(ExcelRagError):
    """A preference was refused: empty, too long, too many, or it holds personal identifiers."""


class RerankFallbackError(ExcelRagError):
    """An A3 eval query did not use the reranker (it was too slow or it failed). The result would
    be the fused order under the name "reranked", so the run stops instead of writing a report."""
