"""
app/schemas/common.py
──────────────────────
Shared Pydantic schemas reused across multiple feature areas.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response schema for the /health endpoint."""

    status: str
    app_name: str
    version: str
    database: str
    environment: str


class MessageResponse(BaseModel):
    """Generic single-message response."""

    message: str


class ErrorResponse(BaseModel):
    """Standard error envelope returned by exception handlers."""

    detail: str
    error_code: Optional[str] = None
    extra: Optional[Any] = None
