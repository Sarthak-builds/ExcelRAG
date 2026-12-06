import logging

import structlog

from excelrag.core.config import LogLevel
from excelrag.core.tracing import add_trace_id


def configure_logging(level: LogLevel) -> None:
    """Send all logs as one JSON object per line, so traces and log tools can parse them."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            add_trace_id,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(level)),
        cache_logger_on_first_use=True,
    )
