"""
app/parser/validator.py
────────────────────────
Stateless validation rules for individual parsed log entries.

Rules (all must pass for a line to be accepted):
  1. Timestamp must be present and parsable.
  2. Log level must be one of the five canonical levels.
  3. Service name must be non-empty.
  4. Message must be non-empty.
  5. Empty / whitespace-only lines are silently skipped upstream.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

# ── Constants ─────────────────────────────────────────────────────────────────

ALLOWED_LOG_LEVELS: frozenset[str] = frozenset(
    {"INFO", "WARNING", "ERROR", "DEBUG", "CRITICAL"}
)

# Supported timestamp formats (most-specific first).
_TIMESTAMP_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y/%m/%d %H:%M:%S",
    "%d-%m-%Y %H:%M:%S",
    "%d/%m/%Y %H:%M:%S",
)


# ── Result dataclass ─────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class ValidationResult:
    """
    Immutable result returned by ``validate_parsed_entry``.

    Attributes
    ----------
    is_valid : bool
        True when all rules pass.
    reason : str
        Human-readable failure reason; empty string when valid.
    """

    is_valid: bool
    reason: str = ""


# ── Helpers ───────────────────────────────────────────────────────────────────

def parse_timestamp(raw: str) -> datetime | None:
    """
    Attempt to parse *raw* using all supported timestamp formats.

    Returns a ``datetime`` on success, or ``None`` if none matched.
    """
    raw = raw.strip()
    for fmt in _TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


# ── Public API ────────────────────────────────────────────────────────────────

def validate_parsed_entry(
    raw_timestamp: str,
    log_level: str,
    service_name: str,
    message: str,
) -> ValidationResult:
    """
    Validate a single parsed log entry against all business rules.

    Parameters
    ----------
    raw_timestamp : str
        The timestamp string extracted from the log line.
    log_level : str
        The extracted log level (e.g. ``"INFO"``).
    service_name : str
        The extracted service name (e.g. ``"AuthService"``).
    message : str
        The extracted log message.

    Returns
    -------
    ValidationResult
        ``is_valid=True`` if all rules pass, ``is_valid=False`` with a
        descriptive ``reason`` otherwise.
    """
    # Rule 1 – Timestamp must be parsable
    if not raw_timestamp or not raw_timestamp.strip():
        return ValidationResult(is_valid=False, reason="Missing timestamp.")

    if parse_timestamp(raw_timestamp) is None:
        return ValidationResult(
            is_valid=False,
            reason=f"Invalid timestamp format: '{raw_timestamp}'.",
        )

    # Rule 2 – Log level must be an allowed value
    if not log_level or not log_level.strip():
        return ValidationResult(is_valid=False, reason="Missing log level.")

    if log_level.upper() not in ALLOWED_LOG_LEVELS:
        return ValidationResult(
            is_valid=False,
            reason=(
                f"Invalid log level '{log_level}'. "
                f"Allowed: {', '.join(sorted(ALLOWED_LOG_LEVELS))}."
            ),
        )

    # Rule 3 – Service name must be present
    if not service_name or not service_name.strip():
        return ValidationResult(is_valid=False, reason="Missing service name.")

    # Rule 4 – Message must be present
    if not message or not message.strip():
        return ValidationResult(is_valid=False, reason="Missing message.")

    return ValidationResult(is_valid=True)
