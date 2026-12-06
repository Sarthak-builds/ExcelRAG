import structlog
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from excelrag.core.tracing import Tracing, add_trace_id


def _tracing(content: bool = False) -> tuple[Tracing, InMemorySpanExporter]:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    return Tracing(provider.get_tracer("test"), content=content), exporter


def test_span_records_name_attributes_and_parent_when_spans_are_nested() -> None:
    tracing, exporter = _tracing()
    with tracing.span("query", **{"excelrag.route": "LOOKUP"}), tracing.span("route"):
        pass
    spans = {s.name: s for s in exporter.get_finished_spans()}
    assert spans["query"].attributes is not None
    assert spans["query"].attributes["excelrag.route"] == "LOOKUP"
    assert spans["route"].parent is not None
    assert spans["route"].parent.span_id == spans["query"].context.span_id


def test_span_records_an_error_status_when_the_block_raises() -> None:
    tracing, exporter = _tracing()
    try:
        with tracing.span("sql.execute"):
            raise ValueError("boom")
    except ValueError:
        pass
    (span,) = exporter.get_finished_spans()
    assert span.status.status_code.name == "ERROR"


def test_text_is_not_recorded_when_content_is_off() -> None:
    tracing, _ = _tracing(content=False)
    assert tracing.text("secret question 9876543210") is None


def test_text_is_redacted_when_content_is_on() -> None:
    tracing, _ = _tracing(content=True)
    assert tracing.text("call 9876543210") == "call [PHONE]"


def test_trace_id_is_added_to_log_records_inside_a_span() -> None:
    tracing, exporter = _tracing()
    with tracing.span("query") as span:
        event = add_trace_id(structlog.get_logger(), "info", {"event": "x"})
    assert event["trace_id"] == format(span.get_span_context().trace_id, "032x")
    assert exporter.get_finished_spans()


def test_trace_id_is_missing_from_log_records_outside_a_span() -> None:
    assert "trace_id" not in add_trace_id(structlog.get_logger(), "info", {"event": "x"})


def test_default_tracing_does_nothing_and_does_not_fail() -> None:
    with Tracing().span("anything", a=1):
        pass
