from collections.abc import Iterator, MutableMapping
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from opentelemetry.trace import NoOpTracer, Span, Status, StatusCode, Tracer

from excelrag.core.redact import redact


class Tracing:
    """The one place business code meets OpenTelemetry. It takes a tracer in its constructor
    (no global provider); with none it does nothing. Text of questions, cells and prompts is
    never recorded unless `content` is on, and then only after redaction."""

    def __init__(self, tracer: Tracer | None = None, *, content: bool = False) -> None:
        self._tracer = tracer or NoOpTracer()
        self._content = content

    @contextmanager
    def span(self, name: str, **attributes: Any) -> Iterator[Span]:
        with self._tracer.start_as_current_span(name, attributes=attributes or None) as span:
            try:
                yield span
            except Exception as error:
                span.set_status(Status(StatusCode.ERROR, str(error)))
                span.record_exception(error)
                raise

    def text(self, value: str) -> str | None:
        """`value` redacted when content tracing is on, else None (leave the attribute out)."""
        return redact(value) if self._content else None


def add_trace_id(
    _logger: object, _method: str, event: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """structlog processor: every log line inside a span carries the trace id."""
    context = trace.get_current_span().get_span_context()
    if context.is_valid:
        event["trace_id"] = format(context.trace_id, "032x")
    return event
