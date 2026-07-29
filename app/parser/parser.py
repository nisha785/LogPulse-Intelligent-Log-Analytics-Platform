"""
app/parser/parser.py
─────────────────────
Core log-line parsing engine for LogPulse Phase 2.

Supported file types
--------------------
  .log / .txt   Lines must follow the canonical format:
                    YYYY-MM-DD HH:MM:SS LEVEL ServiceName Message text here

  .csv          First row is treated as a header and skipped.
                Remaining rows must have at least 4 columns:
                    timestamp, log_level, service_name, message
                (extra columns are ignored)

Design decisions
-----------------
  - The parser is completely stateless; it never touches the database.
  - It returns ``ParsedEntry`` dataclasses so the service layer decides
    what to store.
  - Empty lines are skipped silently (not counted as failures).
  - Validation is delegated entirely to ``app.parser.validator``.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Iterator

from app.parser.validator import (
    ALLOWED_LOG_LEVELS,
    ValidationResult,
    parse_timestamp,
    validate_parsed_entry,
)

# ── Canonical log-line regex ──────────────────────────────────────────────────
#
# Matches lines like:
#   2026-07-29 10:22:15 INFO AuthService Login Successful
#   2026-07-29 10:25:18 ERROR PaymentService Payment Failed: timeout after 30s
#
# Groups:
#   1 → timestamp   (date + time, space-separated)
#   2 → log_level
#   3 → service_name
#   4 → message     (everything to end-of-line)
#
_LOG_LINE_RE = re.compile(
    r"^(?P<timestamp>\d{4}[-/]\d{2}[-/]\d{2}[T ]?\d{2}:\d{2}:\d{2})"
    r"\s+"
    r"(?P<log_level>[A-Z]+)"
    r"\s+"
    r"(?P<service_name>\S+)"
    r"\s+"
    r"(?P<message>.+)$",
    re.IGNORECASE,
)


# ── Result types ─────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class ParsedEntry:
    """
    A single successfully parsed and validated log entry.

    All fields are guaranteed to be non-empty; ``timestamp`` is a proper
    ``datetime`` object.
    """

    timestamp: datetime
    log_level: str          # upper-cased canonical level
    service_name: str
    message: str
    raw_line: str           # the original text (for debugging / audit)


@dataclass
class ParseResult:
    """
    Aggregate result of parsing an entire file.

    Attributes
    ----------
    entries : list[ParsedEntry]
        All successfully parsed entries.
    failures : list[dict]
        One dict per rejected line with ``line_number``, ``raw_line``,
        and ``reason``.
    total_lines_read : int
        Number of non-empty lines that were attempted (skipped blanks
        are NOT counted here).
    """

    entries: list[ParsedEntry] = field(default_factory=list)
    failures: list[dict] = field(default_factory=list)
    total_lines_read: int = 0

    @property
    def parsed_count(self) -> int:
        return len(self.entries)

    @property
    def failed_count(self) -> int:
        return len(self.failures)


# ── Internal helpers ──────────────────────────────────────────────────────────

def _parse_log_line(raw: str) -> tuple[str, str, str, str] | None:
    """
    Apply the canonical regex to *raw*.

    Returns a 4-tuple ``(timestamp_str, log_level, service_name, message)``
    on success, or ``None`` if the line does not match the expected format.
    """
    m = _LOG_LINE_RE.match(raw.strip())
    if not m:
        return None
    return (
        m.group("timestamp"),
        m.group("log_level").upper(),
        m.group("service_name"),
        m.group("message").strip(),
    )


def _process_line(
    raw: str,
    line_number: int,
    result: ParseResult,
    extractor,  # callable(raw) -> tuple|None
) -> None:
    """
    Run extraction → validation → accumulate into *result* for one line.

    Parameters
    ----------
    raw         : The raw text line (may include newline chars).
    line_number : 1-based line number (for failure reporting).
    result      : ``ParseResult`` to mutate in place.
    extractor   : Callable that returns a 4-tuple or None.
    """
    stripped = raw.strip()
    if not stripped:
        return  # blank lines: skip silently, don't count

    result.total_lines_read += 1

    fields = extractor(stripped)
    if fields is None:
        result.failures.append(
            {
                "line_number": line_number,
                "raw_line": stripped,
                "reason": "Line does not match the expected log format.",
            }
        )
        return

    ts_str, log_level, service_name, message = fields
    validation: ValidationResult = validate_parsed_entry(
        ts_str, log_level, service_name, message
    )

    if not validation.is_valid:
        result.failures.append(
            {
                "line_number": line_number,
                "raw_line": stripped,
                "reason": validation.reason,
            }
        )
        return

    result.entries.append(
        ParsedEntry(
            timestamp=parse_timestamp(ts_str),  # type: ignore[arg-type]
            log_level=log_level,
            service_name=service_name,
            message=message,
            raw_line=stripped,
        )
    )


# ── Parser implementations ────────────────────────────────────────────────────

def _parse_log_txt(content: str) -> ParseResult:
    """Parse a .log or .txt file line by line."""
    result = ParseResult()
    for line_number, raw in enumerate(content.splitlines(), start=1):
        _process_line(raw, line_number, result, _parse_log_line)
    return result


def _parse_csv(content: str) -> ParseResult:
    """
    Parse a .csv file.

    The first non-empty row is treated as the header and skipped.
    All subsequent rows must have at least 4 columns in order:
        [0] timestamp, [1] log_level, [2] service_name, [3] message
    """
    result = ParseResult()
    reader = csv.reader(io.StringIO(content))
    header_skipped = False

    for line_number, row in enumerate(reader, start=1):
        # Skip completely empty rows
        if not any(cell.strip() for cell in row):
            continue

        # Skip the first non-empty row (header)
        if not header_skipped:
            header_skipped = True
            continue

        # Need at least 4 columns
        if len(row) < 4:
            result.total_lines_read += 1
            result.failures.append(
                {
                    "line_number": line_number,
                    "raw_line": ",".join(row),
                    "reason": f"CSV row has only {len(row)} column(s); need at least 4.",
                }
            )
            continue

        ts_str = row[0].strip()
        log_level = row[1].strip().upper()
        service_name = row[2].strip()
        message = row[3].strip()

        # Treat as if it were a plain-text line for validation purposes
        def csv_extractor(raw: str, _r=row) -> tuple:  # noqa: ANN001
            return (ts_str, log_level, service_name, message)

        _process_line(
            ",".join(row),
            line_number,
            result,
            csv_extractor,
        )

    return result


# ── Public entry point ────────────────────────────────────────────────────────

def parse_file(file_path: str) -> ParseResult:
    """
    Parse the log file at *file_path* and return a ``ParseResult``.

    The parser is selected automatically based on the file extension:
      ``.log`` / ``.txt``  → regex-based line parser
      ``.csv``             → CSV column parser

    Parameters
    ----------
    file_path : str
        Absolute or relative path to the file on disk.

    Returns
    -------
    ParseResult
        Contains all valid ``ParsedEntry`` objects plus failure details.

    Raises
    ------
    FileNotFoundError
        If *file_path* does not exist.
    ValueError
        If the file extension is not supported.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = path.suffix.lower()
    if extension not in {".log", ".txt", ".csv"}:
        raise ValueError(f"Unsupported file extension: '{extension}'")

    # Read with UTF-8; fall back to latin-1 for legacy log files
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        content = path.read_text(encoding="latin-1")

    if extension == ".csv":
        return _parse_csv(content)
    return _parse_log_txt(content)
