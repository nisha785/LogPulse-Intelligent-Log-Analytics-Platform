"""
app/schemas/analytics.py
─────────────────────────
Pydantic v2 response schemas for Phase 3 Analytics APIs.
"""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


# ── /analytics/summary ────────────────────────────────────────────────────────

class SummaryResponse(BaseModel):
    """Total log count broken down by level."""

    total_logs: int = Field(description="Total number of parsed log entries.")
    info: int      = Field(description="Count of INFO level logs.")
    warning: int   = Field(description="Count of WARNING level logs.")
    error: int     = Field(description="Count of ERROR level logs.")
    debug: int     = Field(description="Count of DEBUG level logs.")
    critical: int  = Field(description="Count of CRITICAL level logs.")


# ── /analytics/services ───────────────────────────────────────────────────────

class ServiceCountItem(BaseModel):
    """Log count for a single service."""

    rank: int
    service_name: str
    log_count: int


class ServicesResponse(BaseModel):
    """Top services ranked by log volume."""

    total_services: int
    services: list[ServiceCountItem]


# ── /analytics/errors ─────────────────────────────────────────────────────────

class ErrorMessageItem(BaseModel):
    """Frequency of a specific error message."""

    message: str
    occurrence: int


class ErrorsResponse(BaseModel):
    """Most frequent ERROR log messages."""

    total_error_logs: int
    top_errors: list[ErrorMessageItem]


# ── /analytics/trends ─────────────────────────────────────────────────────────

class DailyTrendItem(BaseModel):
    """Log count for a single calendar day."""

    date: str = Field(description="Date in YYYY-MM-DD format.")
    log_count: int


class TrendsResponse(BaseModel):
    """Daily log volume over time."""

    total_days: int
    trends: list[DailyTrendItem]


# ── /analytics/alerts ─────────────────────────────────────────────────────────

class AlertItem(BaseModel):
    """A single triggered alert."""

    alert_id: str
    severity: str = Field(description="LOW | MEDIUM | HIGH | CRITICAL")
    message: str
    description: str


class AlertsResponse(BaseModel):
    """Rule-based alert evaluation result."""

    system_status: str = Field(description="HEALTHY | WARNING | DEGRADED | CRITICAL")
    total_alerts: int
    alerts: list[AlertItem]
    summary: SummaryResponse = Field(description="The summary that was evaluated.")


# ── /analytics/distribution ───────────────────────────────────────────────────

class LevelDistributionItem(BaseModel):
    log_level: str
    count: int
    percentage: float


class DistributionResponse(BaseModel):
    distribution: list[LevelDistributionItem]


# ── /analytics/unique-services ────────────────────────────────────────────────

class UniqueServicesResponse(BaseModel):
    unique_count: int
    services: list[str]


# ── Unavailable response ──────────────────────────────────────────────────────

class AnalyticsUnavailableResponse(BaseModel):
    """Returned when PySpark / Java is not available on the server."""

    detail: str
    hint: str
