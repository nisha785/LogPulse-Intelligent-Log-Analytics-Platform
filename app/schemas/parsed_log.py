"""
app/schemas/parsed_log.py
──────────────────────────
Pydantic v2 schemas for the Phase 2 log-parsing API.

Naming convention:
  *Request  – inbound payload (what the client sends)
  *Response – outbound payload (what the API returns)
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ── Request ───────────────────────────────────────────────────────────────────

class ParseLogsRequest(BaseModel):
    """
    Payload for ``POST /api/v1/logs/parse``.

    The client supplies the ID of a previously uploaded file.
    The API reads the file from disk, parses it, and stores results in MySQL.
    """

    uploaded_file_id: int = Field(
        ...,
        gt=0,
        description="Primary key of the ``UploadedFile`` record to parse.",
        examples=[1],
    )


# ── ParsedLog response ────────────────────────────────────────────────────────

class ParsedLogResponse(BaseModel):
    """
    Full representation of a single ``ParsedLog`` database record.
    Returned by GET /api/v1/logs and GET /api/v1/logs/{id}.
    """

    model_config = {"from_attributes": True}

    id: int
    uploaded_file_id: int
    timestamp: datetime
    log_level: str
    service_name: str
    message: str
    created_at: datetime


# ── Parse operation result ────────────────────────────────────────────────────

class FailedLogEntry(BaseModel):
    """Detail about a single line that could not be parsed / validated."""

    line_number: int
    raw_line: str
    reason: str


class ParseLogsResponse(BaseModel):
    """
    Top-level response for ``POST /api/v1/logs/parse``.

    Matches the shape specified in the Phase 2 requirements::

        {
            "success": true,
            "parsed_logs": 250,
            "failed_logs": 2
        }

    The ``failures`` list is included for developer convenience but can be
    omitted by the client if not needed.
    """

    success: bool = True
    parsed_logs: int = Field(description="Number of log lines successfully parsed and stored.")
    failed_logs: int = Field(description="Number of log lines that were rejected.")
    failures: Optional[list[FailedLogEntry]] = Field(
        default=None,
        description="Details of each rejected line (omitted when all lines pass).",
    )


# ── Delete response ───────────────────────────────────────────────────────────

class DeleteLogResponse(BaseModel):
    """Response returned after a successful DELETE /api/v1/logs/{id}."""

    message: str
    deleted_id: int
