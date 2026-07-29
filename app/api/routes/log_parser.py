"""
app/api/routes/log_parser.py
─────────────────────────────
Phase 2 – Log Parsing API routes.

Endpoints
---------
  POST   /api/v1/logs/parse        – parse an uploaded file and store results
  GET    /api/v1/logs              – list all parsed log entries
  GET    /api/v1/logs/{id}         – retrieve one parsed log entry
  DELETE /api/v1/logs/{id}         – delete one parsed log entry

All endpoints require a valid JWT Bearer token (via ``get_current_user``).
Database sessions and logging reuse the existing Phase 1 infrastructure.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.database.session import get_db
from app.models.user import User
from app.schemas.parsed_log import (
    DeleteLogResponse,
    ParsedLogResponse,
    ParseLogsRequest,
    ParseLogsResponse,
)
from app.services.log_parser_service import (
    delete_parsed_log,
    get_all_parsed_logs,
    get_parsed_log_by_id,
    parse_uploaded_file,
)
from app.utils.dependencies import get_current_user

logger = get_logger(__name__)

router = APIRouter(prefix="/logs", tags=["Log Parser"])


# ── POST /logs/parse ──────────────────────────────────────────────────────────

@router.post(
    "/parse",
    response_model=ParseLogsResponse,
    status_code=status.HTTP_200_OK,
    summary="Parse an uploaded log file",
    description=(
        "Reads the specified uploaded file from disk, parses it line by line, "
        "validates each entry, and stores all valid records in MySQL.\n\n"
        "**Accepted file types:** `.log`, `.txt`, `.csv`\n\n"
        "**Extracted fields:** `timestamp`, `log_level`, `service_name`, `message`\n\n"
        "**Required format (`.log` / `.txt`):**\n"
        "```\n"
        "YYYY-MM-DD HH:MM:SS LEVEL ServiceName Message text\n"
        "```\n\n"
        "Returns the count of successfully parsed and failed lines."
    ),
)
def parse_logs(
    payload: ParseLogsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ParseLogsResponse:
    logger.info(
        "Parse request: file_id=%d user_id=%d",
        payload.uploaded_file_id,
        current_user.id,
    )
    return parse_uploaded_file(payload.uploaded_file_id, db)


# ── GET /logs ─────────────────────────────────────────────────────────────────

@router.get(
    "/",
    response_model=list[ParsedLogResponse],
    status_code=status.HTTP_200_OK,
    summary="List all parsed log entries",
    description=(
        "Returns every parsed log entry stored in MySQL, ordered newest-first. "
        "Requires a valid Bearer token."
    ),
)
def list_logs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ParsedLogResponse]:
    logs = get_all_parsed_logs(db)
    logger.debug(
        "List logs: returning %d entries (requested by user_id=%d)",
        len(logs),
        current_user.id,
    )
    return logs  # type: ignore[return-value]


# ── GET /logs/{id} ────────────────────────────────────────────────────────────

@router.get(
    "/{log_id}",
    response_model=ParsedLogResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single parsed log entry",
    description=(
        "Retrieve one parsed log entry by its primary key. "
        "Returns HTTP 404 if the ID does not exist."
    ),
)
def get_log(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ParsedLogResponse:
    log = get_parsed_log_by_id(log_id, db)
    logger.debug(
        "Get log: id=%d requested by user_id=%d",
        log_id,
        current_user.id,
    )
    return log  # type: ignore[return-value]


# ── DELETE /logs/{id} ─────────────────────────────────────────────────────────

@router.delete(
    "/{log_id}",
    response_model=DeleteLogResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a parsed log entry",
    description=(
        "Permanently delete one parsed log entry by its primary key. "
        "Returns HTTP 404 if the ID does not exist."
    ),
)
def delete_log(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DeleteLogResponse:
    deleted = delete_parsed_log(log_id, db)
    logger.info(
        "Log deleted: id=%d by user_id=%d",
        log_id,
        current_user.id,
    )
    return DeleteLogResponse(
        message=f"ParsedLog with id={log_id} successfully deleted.",
        deleted_id=deleted.id,
    )
