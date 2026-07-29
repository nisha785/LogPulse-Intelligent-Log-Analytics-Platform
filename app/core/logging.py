"""
app/core/logging.py
───────────────────
Structured logging configuration for LogPulse.

Sets up a rotating-file + console handler with a consistent format.
Call `setup_logging()` once at application start-up (in main.py).
"""

from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from app.core.config import settings

# ── Constants ─────────────────────────────────────────────────────────────────
LOG_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s"
)
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
MAX_BYTES = 10 * 1024 * 1024   # 10 MB per log file
BACKUP_COUNT = 5               # keep last 5 rotated files


def setup_logging() -> None:
    """
    Configure the root logger with:
      - A coloured StreamHandler  (stdout)
      - A RotatingFileHandler     (logs/logpulse.log)

    Safe to call multiple times; subsequent calls are no-ops.
    """
    root_logger = logging.getLogger()

    # Guard: already configured
    if root_logger.handlers:
        return

    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    root_logger.setLevel(level)

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)

    # ── Console handler ───────────────────────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # ── File handler ──────────────────────────────────────────────────────
    log_dir = os.path.dirname(settings.log_file)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)

    file_handler = RotatingFileHandler(
        filename=settings.log_file,
        maxBytes=MAX_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # Silence overly verbose third-party loggers in production
    if not settings.debug:
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
        logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

    root_logger.info(
        "Logging initialised | level=%s | file=%s",
        settings.log_level,
        settings.log_file,
    )


def get_logger(name: str) -> logging.Logger:
    """
    Factory: return a named logger.

    Usage::

        from app.core.logging import get_logger
        logger = get_logger(__name__)
    """
    return logging.getLogger(name)
