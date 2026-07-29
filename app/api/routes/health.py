"""
app/api/routes/health.py
─────────────────────────
System health & test routes:
  GET /health           – public health-check (database ping included)
  GET /health/protected – JWT-protected smoke-test endpoint
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.core.config import settings
from app.core.logging import get_logger
from app.database.session import check_db_connection
from app.models.user import User
from app.schemas.common import HealthResponse, MessageResponse
from app.utils.dependencies import get_current_user

logger = get_logger(__name__)

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "/",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Application health check",
    description=(
        "Public endpoint. Returns the application version, environment, "
        "and database connectivity status."
    ),
)
def health_check() -> HealthResponse:
    db_ok = check_db_connection()
    response = HealthResponse(
        status="healthy" if db_ok else "degraded",
        app_name=settings.app_name,
        version=settings.app_version,
        database="connected" if db_ok else "unreachable",
        environment=settings.app_env,
    )
    logger.info("Health check: status=%s db=%s", response.status, response.database)
    return response


@router.get(
    "/protected",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="JWT-protected smoke test",
    description=(
        "Requires a valid Bearer token. "
        "Returns a greeting confirming the token is accepted."
    ),
)
def protected_test(
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    logger.debug("Protected test endpoint accessed by user id=%d", current_user.id)
    return MessageResponse(
        message=f"Hello, {current_user.username}! Your JWT is valid. Welcome to LogPulse."
    )
