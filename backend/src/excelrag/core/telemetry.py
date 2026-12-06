from fastapi import FastAPI
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SpanExporter,
)

from excelrag.core.config import Settings
from excelrag.core.tracing import Tracing


def _exporters(settings: Settings) -> list[SpanExporter]:
    exporters: list[SpanExporter] = []
    if settings.otel_exporter_otlp_endpoint:
        exporters.append(OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint))
    if settings.trace_console:
        exporters.append(ConsoleSpanExporter())
    return exporters


def build_tracing(settings: Settings, service_name: str) -> tuple[Tracing, TracerProvider]:
    """One provider per process, passed down (no global). With no exporter set, spans are made
    but go nowhere: tracing costs almost nothing and nothing leaves the machine."""
    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    for exporter in _exporters(settings):
        provider.add_span_processor(BatchSpanProcessor(exporter))
    return Tracing(provider.get_tracer("excelrag"), content=settings.trace_content), provider


def instrument_app(app: FastAPI, provider: TracerProvider) -> None:
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
