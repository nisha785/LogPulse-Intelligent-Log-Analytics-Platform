"""
app/services/log_parser_service.py
────────────────────────────────────
Phase 2 service layer: orchestrates file reading, parsing, validation,
and database persistence for log parsing operations.

Reuses:
  - Existing ``get_db`` session dependency (passed in by callers)
  - Existing ``get_logger`` from app.core.logging
  - Existing exception classes from app.core.exceptions
  - The stateless parser from app.parser.parser
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundException
from app.core.logging import get_logger
from app.models.parsed_log import ParsedLog
from app.models.uploaded_file import UploadedFile
from app.parser.parser import ParseResult, parse_file
from app.schemas.parsed_log import ParseLogsResponse, FailedLogEntry

logger = get_logger(__name__)


# ── Parse operation ───────────────────────────────────────────────────────────

def parse_uploaded_file(uploaded_file_id: int, db: Session) -> ParseLogsResponse:
    """
    End-to-end parse pipeline for a single uploaded file.

    Steps
    -----
    1. Look up the ``UploadedFile`` record (404 if missing).
    2. Verify the physical file still exists on disk.
    3. Delegate to ``app.parser.parser.parse_file`` (pure function).
    4. Bulk-insert all valid ``ParsedEntry`` objects as ``ParsedLog`` rows.
    5. Return a ``ParseLogsResponse`` with success/failure counts.

    Parameters
    ----------
    uploaded_file_id : int
        Primary key of the ``UploadedFile`` to parse.
    db : Session
        Active SQLAlchemy session (injected by FastAPI dependency).

    Returns
    -------
    ParseLogsResponse
        Contains ``parsed_logs``, ``failed_logs``, and optional ``failures``.

    Raises
    ------
    ResourceNotFoundException (HTTP 404)
        If the file record does not exist.
    FileNotFoundError
        If the physical file is missing from disk (caught and returned
        as a failure in the response rather than crashing).
    """
    # ── Step 1: Fetch metadata record ─────────────────────────────────────
    file_record: UploadedFile | None = (
        db.query(UploadedFile)
        .filter(UploadedFile.id == uploaded_file_id)
        .first()
    )
    if file_record is None:
        logger.warning("Parse requested for non-existent file id=%d", uploaded_file_id)
        raise ResourceNotFoundException(resource=f"UploadedFile with id={uploaded_file_id}")

    logger.info(
        "Starting parse: file_id=%d path=%s",
        file_record.id,
        file_record.file_path,
    )

    # ── Step 2: Invoke the parser ──────────────────────────────────────────
    try:
        result: ParseResult = parse_file(file_record.file_path)
    except FileNotFoundError:
        logger.error(
            "Physical file missing from disk: file_id=%d path=%s",
            file_record.id,
            file_record.file_path,
        )
        return ParseLogsResponse(
            success=False,
            parsed_logs=0,
            failed_logs=1,
            failures=[
                FailedLogEntry(
                    line_number=0,
                    raw_line="",
                    reason=f"File not found on disk: {file_record.file_path}",
                )
            ],
        )

    logger.info(
        "Parse complete: file_id=%d total_read=%d parsed=%d failed=%d",
        file_record.id,
        result.total_lines_read,
        result.parsed_count,
        result.failed_count,
    )

    # ── Step 3: Bulk-insert valid entries ──────────────────────────────────
    if result.entries:
        db_records = [
            ParsedLog(
                uploaded_file_id=file_record.id,
                timestamp=entry.timestamp,
                log_level=entry.log_level,
                service_name=entry.service_name,
                message=entry.message,
            )
            for entry in result.entries
        ]
        db.bulk_save_objects(db_records)
        db.commit()
        logger.info(
            "Inserted %d ParsedLog rows for file_id=%d",
            len(db_records),
            file_record.id,
        )

    # ── Step 4: Build response ─────────────────────────────────────────────
    failure_details = (
        [
            FailedLogEntry(
                line_number=f["line_number"],
                raw_line=f["raw_line"],
                reason=f["reason"],
            )
            for f in result.failures
        ]
        if result.failures
        else None
    )

    return ParseLogsResponse(
        success=True,
        parsed_logs=result.parsed_count,
        failed_logs=result.failed_count,
        failures=failure_details,
    )


# ── Query helpers ─────────────────────────────────────────────────────────────

def get_all_parsed_logs(db: Session) -> list[ParsedLog]:
    """
    Return every ``ParsedLog`` record, ordered newest-first by ``created_at``.
    """
    return (
        db.query(ParsedLog)
        .order_by(ParsedLog.created_at.desc())
        .all()
    )


def get_parsed_log_by_id(log_id: int, db: Session) -> ParsedLog:
    """
    Fetch a single ``ParsedLog`` by primary key.

    Raises
    ------
    ResourceNotFoundException (HTTP 404)
        If no record with *log_id* exists.
    """
    record = db.query(ParsedLog).filter(ParsedLog.id == log_id).first()
    if record is None:
        raise ResourceNotFoundException(resource=f"ParsedLog with id={log_id}")
    return record


def delete_parsed_log(log_id: int, db: Session) -> ParsedLog:
    """
    Delete a single ``ParsedLog`` by primary key and return the deleted record.

    Raises
    ------
    ResourceNotFoundException (HTTP 404)
        If no record with *log_id* exists.
    """
    record = get_parsed_log_by_id(log_id, db)
    db.delete(record)
    db.commit()
    logger.info("ParsedLog id=%d deleted.", log_id)
    return record
