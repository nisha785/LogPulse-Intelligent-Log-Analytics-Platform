"""
app/api/routes/analytics.py
────────────────────────────
Phase 3 – PySpark Analytics API routes.

All endpoints
  - Require a valid JWT Bearer token (``get_current_user``).
  - Reuse existing ``get_db`` session dependency.
  - Return HTTP 503 if PySpark / Java is unavailable on the host.

Route map (all under /api/v1/analytics/):
  GET /summary           – log counts per level
  GET /services          – top services by log count
  GET /errors            – most frequent error messages
  GET /trends            – daily log volume
  GET /alerts            – rule-based alert evaluation
  GET /distribution      – log-level distribution with percentages
  GET /unique-services   – unique service names and count
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.analytics.analytics_service import (
    run_error_analytics,
    run_log_level_distribution,
    run_service_analytics,
    run_summary_analytics,
    run_trends_analytics,
    run_unique_services,
)
from app.analytics.rules import evaluate_rules, get_system_status
from app.analytics.spark_engine import SparkUnavailableError
from app.core.logging import get_logger
from app.database.session import get_db
from app.models.user import User
from app.schemas.analytics import (
    AlertItem,
    AlertsResponse,
    DailyTrendItem,
    DistributionResponse,
    ErrorMessageItem,
    ErrorsResponse,
    LevelDistributionItem,
    ServiceCountItem,
    ServicesResponse,
    SummaryResponse,
    TrendsResponse,
    UniqueServicesResponse,
)
from app.utils.dependencies import get_current_user

logger = get_logger(__name__)

router = APIRouter(prefix="/analytics", tags=["Analytics (Phase 3)"])

# ── Helper: uniform 503 when Spark is not available ─────────────────────────

def _spark_unavailable_response(exc: SparkUnavailableError) -> JSONResponse:
    logger.warning("Analytics request rejected – Spark unavailable: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "detail": str(exc),
            "hint": (
                "PySpark requires Java 8, 11, or 17. "
                "Install Java from https://adoptium.net and set JAVA_HOME, "
                "then restart the server."
            ),
        },
    )


# ── GET /analytics/summary ────────────────────────────────────────────────────

@router.get(
    "/summary",
    response_model=SummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Log level summary",
    description=(
        "Returns total log count and per-level breakdown (INFO / WARNING / ERROR / "
        "DEBUG / CRITICAL) computed via PySpark on the ``parsed_logs`` table.\n\n"
        "Requires a valid Bearer token."
    ),
)
def get_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logger.info("Summary analytics requested by user_id=%d", current_user.id)
    try:
        result = run_summary_analytics(db)
        return SummaryResponse(**result)
    except SparkUnavailableError as exc:
        return _spark_unavailable_response(exc)


# ── GET /analytics/services ───────────────────────────────────────────────────

@router.get(
    "/services",
    response_model=ServicesResponse,
    status_code=status.HTTP_200_OK,
    summary="Top services by log count",
    description=(
        "Returns all services ranked by log volume in descending order. "
        "Identifies the most active service. Requires a valid Bearer token."
    ),
)
def get_services(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logger.info("Services analytics requested by user_id=%d", current_user.id)
    try:
        items = run_service_analytics(db)
        return ServicesResponse(
            total_services=len(items),
            services=[ServiceCountItem(**i) for i in items],
        )
    except SparkUnavailableError as exc:
        return _spark_unavailable_response(exc)


# ── GET /analytics/errors ─────────────────────────────────────────────────────

@router.get(
    "/errors",
    response_model=ErrorsResponse,
    status_code=status.HTTP_200_OK,
    summary="Most frequent error messages",
    description=(
        "Returns the top 20 most common ERROR log messages ordered by frequency. "
        "Requires a valid Bearer token."
    ),
)
def get_errors(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logger.info("Error analytics requested by user_id=%d", current_user.id)
    try:
        items = run_error_analytics(db)
        total_errors = sum(i["occurrence"] for i in items)
        return ErrorsResponse(
            total_error_logs=total_errors,
            top_errors=[ErrorMessageItem(**i) for i in items],
        )
    except SparkUnavailableError as exc:
        return _spark_unavailable_response(exc)


# ── GET /analytics/trends ─────────────────────────────────────────────────────

@router.get(
    "/trends",
    response_model=TrendsResponse,
    status_code=status.HTTP_200_OK,
    summary="Daily log volume trends",
    description=(
        "Returns log count grouped by calendar day in ascending date order. "
        "Useful for identifying traffic spikes. Requires a valid Bearer token."
    ),
)
def get_trends(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logger.info("Trends analytics requested by user_id=%d", current_user.id)
    try:
        items = run_trends_analytics(db)
        return TrendsResponse(
            total_days=len(items),
            trends=[DailyTrendItem(**i) for i in items],
        )
    except SparkUnavailableError as exc:
        return _spark_unavailable_response(exc)


# ── GET /analytics/alerts ─────────────────────────────────────────────────────

@router.get(
    "/alerts",
    response_model=AlertsResponse,
    status_code=status.HTTP_200_OK,
    summary="Rule-based alert evaluation",
    description=(
        "Evaluates threshold-based alert rules against the current log summary.\n\n"
        "**Built-in rules:**\n"
        "- ERROR > 10 → High Error Rate (HIGH)\n"
        "- CRITICAL > 3 → Critical Service Failure (CRITICAL)\n"
        "- WARNING > 20 → High Warning Volume (MEDIUM)\n"
        "- Total > 1000 → High Log Volume (LOW)\n"
        "- DEBUG > 0 → Debug Logs Detected (LOW)\n"
        "- ERROR% > 30% → Error-Dominant Profile (HIGH)\n\n"
        "Returns an empty alerts list when the system is healthy. "
        "Requires a valid Bearer token."
    ),
)
def get_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logger.info("Alerts evaluation requested by user_id=%d", current_user.id)
    try:
        summary = run_summary_analytics(db)
        triggered = evaluate_rules(summary)
        sys_status = get_system_status(triggered)

        return AlertsResponse(
            system_status=sys_status,
            total_alerts=len(triggered),
            alerts=[AlertItem(**a) for a in triggered],
            summary=SummaryResponse(**summary),
        )
    except SparkUnavailableError as exc:
        return _spark_unavailable_response(exc)


# ── GET /analytics/distribution ───────────────────────────────────────────────

@router.get(
    "/distribution",
    response_model=DistributionResponse,
    status_code=status.HTTP_200_OK,
    summary="Log level distribution with percentages",
    description=(
        "Returns the percentage share of each log level. "
        "Requires a valid Bearer token."
    ),
)
def get_distribution(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logger.info("Distribution analytics requested by user_id=%d", current_user.id)
    try:
        items = run_log_level_distribution(db)
        return DistributionResponse(
            distribution=[LevelDistributionItem(**i) for i in items]
        )
    except SparkUnavailableError as exc:
        return _spark_unavailable_response(exc)


# ── GET /analytics/unique-services ────────────────────────────────────────────

@router.get(
    "/unique-services",
    response_model=UniqueServicesResponse,
    status_code=status.HTTP_200_OK,
    summary="Unique service names",
    description=(
        "Returns the total count of distinct services and their names. "
        "Requires a valid Bearer token."
    ),
)
def get_unique_services(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logger.info("Unique services requested by user_id=%d", current_user.id)
    try:
        result = run_unique_services(db)
        return UniqueServicesResponse(**result)
    except SparkUnavailableError as exc:
        return _spark_unavailable_response(exc)
