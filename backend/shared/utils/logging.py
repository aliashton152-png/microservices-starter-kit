"""Logging configuration for microservices."""
import logging
import json
import sys
from datetime import datetime
from typing import Any, Dict


class JSONFormatter(logging.Formatter):
    """JSON log formatter for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data: Dict[str, Any] = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        if hasattr(record, "extra_data"):
            log_data.update(record.extra_data)

        return json.dumps(log_data)


def setup_logging(service_name: str, log_level: str = "INFO") -> None:
    """Set up structured logging for a microservice."""
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))

    # Console handler with JSON formatter
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    formatter = JSONFormatter()
    console_handler.setFormatter(formatter)

    # Remove existing handlers
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)

    # Set service name in all logs
    logging.getLogger(service_name).setLevel(getattr(logging, log_level.upper()))


class StructuredLogger:
    """Wrapper for structured logging with context."""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def log_with_context(self, level: str, message: str, **context) -> None:
        """Log message with additional context."""
        log_func = getattr(self.logger, level.lower())
        record = self.logger.makeRecord(
            self.logger.name,
            getattr(logging, level.upper()),
            "unknown",
            0,
            message,
            (),
            None,
        )
        record.extra_data = context
        log_func(message)

    def info(self, message: str, **context) -> None:
        """Log info level."""
        self.log_with_context("info", message, **context)

    def error(self, message: str, **context) -> None:
        """Log error level."""
        self.log_with_context("error", message, **context)

    def warning(self, message: str, **context) -> None:
        """Log warning level."""
        self.log_with_context("warning", message, **context)

    def debug(self, message: str, **context) -> None:
        """Log debug level."""
        self.log_with_context("debug", message, **context)
