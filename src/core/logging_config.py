"""
Logging configuration for the Hermes-Mimo Integration Agent.

This module sets up structured logging using structlog for better
log aggregation and analysis.
"""

import logging
import sys
from typing import Any

import structlog
from src.core.config import get_settings


def setup_logging() -> None:
    """
    Configure structured logging for the application.

    Sets up structlog with JSON formatting for production and
    human-readable formatting for development.
    """
    settings = get_settings()

    # Determine log level
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    # Configure logging handlers
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    # Configure root logger
    logging.basicConfig(
        format="%(message)s",
        level=log_level,
        handlers=[handler],
    )

    # Configure structlog processors based on environment
    if settings.is_production:
        # JSON formatting for production
        processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    else:
        # Human-readable formatting for development
        processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
            structlog.dev.ConsoleRenderer(colors=True),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = __name__) -> Any:
    """
    Get a configured logger instance.

    Args:
        name: Logger name, typically __name__.

    Returns:
        Configured logger instance.
    """
    return structlog.get_logger(name)
