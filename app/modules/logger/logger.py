import logging
import os
import sys
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

from config import settings

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def add_source_path(record: logging.LogRecord) -> bool:
    """Add source path to logging record."""
    path = Path(record.pathname)
    if path.is_relative_to(PROJECT_ROOT):
        source_path = path.relative_to(PROJECT_ROOT)
    else:
        source_path = Path(path.name)
    record.source_path = Path(*source_path.parts[-3:]).as_posix()
    return True


def get_root_logger(logger_name):
    """Get the logger object"""

    logger = logging.getLogger(logger_name)
    debug_path = Path(settings.LOGS) / "debug"
    error_path = Path(settings.LOGS) / "error"
    debug_path.mkdir(parents=True, exist_ok=True)
    error_path.mkdir(parents=True, exist_ok=True)
    try:
        logger = logging.getLogger(__name__)

        logger.setLevel(logging.DEBUG)

        debug_handler = TimedRotatingFileHandler(
            debug_path / "debug.log",
            when="midnight",
            interval=1,
            backupCount=30,
            encoding="utf-8",
        )
        error_handler = TimedRotatingFileHandler(
            error_path / "error.log",
            when="midnight",
            interval=1,
            backupCount=30,
            encoding="utf-8",
        )

        class DebugFilter(logging.Filter):
            def filter(self, record):
                return logging.DEBUG <= record.levelno < logging.ERROR

        class ErrorFilter(logging.Filter):
            def filter(self, record):
                return record.levelno >= logging.ERROR

        debug_handler.addFilter(DebugFilter())
        error_handler.addFilter(ErrorFilter())
        debug_handler.addFilter(add_source_path)
        error_handler.addFilter(add_source_path)

        format_str = "[%(asctime)s] | %(levelname)s [%(thread)d] [%(source_path)s:%(lineno)s] %(message)s"
        debug_formatter = logging.Formatter(format_str)
        error_formatter = logging.Formatter(format_str)

        debug_handler.setFormatter(debug_formatter)
        error_handler.setFormatter(error_formatter)

        logger.addHandler(debug_handler)
        logger.addHandler(error_handler)

        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        handler = logging.StreamHandler(sys.stdout)
        handler.addFilter(add_source_path)
        handler.setLevel(logging.DEBUG)
        handler.setFormatter(error_formatter)
        logger.addHandler(handler)

        logger.propagate = True
    except KeyboardInterrupt:
        logger.warning("Cancelled by user")
    except Exception:
        logger.exception("Unhandled error")
        raise
    return logger


LOGGER = get_root_logger(os.environ.get("ROOT_LOGGER", "root"))


def setup_uvicorn_access_logger_filter():
    """Configure filter for uvicorn access logger to exclude /check-health logs"""
    uvicorn_access_logger = logging.getLogger("uvicorn.access")

    class HealthCheckFilter(logging.Filter):
        """Filter to exclude health check request logs"""

        def filter(self, record):
            message = record.getMessage()
            return "/check-health" not in message

    has_filter = any(
        isinstance(f, HealthCheckFilter) for f in uvicorn_access_logger.filters
    )
    if not has_filter:
        uvicorn_access_logger.addFilter(HealthCheckFilter())


setup_uvicorn_access_logger_filter()
