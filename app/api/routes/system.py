"""
app/api/routes/system.py
─────────────────────────
Phase 4 – System health & info endpoints.

Routes
------
  GET /api/v1/system/health  – detailed system health (public)
  GET /api/v1/system/info    – runtime info (protected)
"""
from __future__ import annotations

import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any

import psutil
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.analytics.spark_engine import _find_compatible_java, _get_java_major_version, is_spark_available
from app.core.config import settings
from app.core.logging import get_logger
from app.database.session import check_db_connection, get_db
from app.models.parsed_log import ParsedLog
from app.models.uploaded_file import UploadedFile
from app.models.user import User
from app.utils.dependencies import get_current_user

logger = get_logger(__name__)
router = APIRouter(prefix="/system", tags=["System (Phase 4)"])

# Track server start time
_START_TIME = time.time()


def _get_java_version() -> str:
    """Return the Java version string or 'unavailable'."""
    java_home = _find_compatible_java()
    if not java_home:
        return "unavailable"
    major = _get_java_major_version(java_home)
    return f"Java {major}" if major else "unknown"


def _get_disk_usage() -> dict[str, Any]:
    usage = psutil.disk_usage(".")
    return {
        "total_gb": round(usage.total / 1e9, 2),
        "used_gb": round(usage.used / 1e9, 2),
        "free_gb": round(usage.free / 1e9, 2),
        "percent_used": usage.percent,
    }


def _get_memory_usage() -> dict[str, Any]:
    mem = psutil.virtual_memory()
    return {
        "total_gb": round(mem.total / 1e9, 2),
        "used_gb": round(mem.used / 1e9, 2),
        "available_gb": round(mem.available / 1e9, 2),
        "percent_used": mem.percent,
    }


# ── GET /system/health ────────────────────────────────────────────────────────

@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Detailed system health check",
    description=(
        "Returns database status, Spark availability, Python/Java versions, "
        "memory and disk usage, and application uptime."
    ),
    response_model=None,
)
def system_health() -> dict[str, Any]:
    db_ok = check_db_connection()
    spark_ok = is_spark_available()
    uptime_seconds = int(time.time() - _START_TIME)
    uptime_str = f"{uptime_seconds // 3600}h {(uptime_seconds % 3600) // 60}m {uptime_seconds % 60}s"

    health = {
        "status": "healthy" if db_ok else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime": uptime_str,
        "uptime_seconds": uptime_seconds,
        "components": {
            "database": {
                "status": "connected" if db_ok else "unreachable",
                "host": settings.db_host,
                "port": settings.db_port,
                "name": settings.db_name,
            },
            "spark": {
                "status": "available" if spark_ok else "unavailable",
                "pyspark_version": _get_pyspark_version(),
            },
            "java": {
                "status": "available" if _find_compatible_java() else "unavailable",
                "version": _get_java_version(),
            },
        },
        "system": {
            "memory": _get_memory_usage(),
            "disk": _get_disk_usage(),
            "cpu_percent": psutil.cpu_percent(interval=0.1),
        },
    }
    logger.info("System health check: status=%s db=%s spark=%s", health["status"], db_ok, spark_ok)
    return health


# ── GET /system/info ──────────────────────────────────────────────────────────

@router.get(
    "/info",
    status_code=status.HTTP_200_OK,
    summary="Runtime application info (protected)",
    description="Returns runtime configuration and statistics. Requires a valid Bearer token.",
    response_model=None,
)
def system_info(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    total_users = db.query(User).count()
    total_files = db.query(UploadedFile).count()
    total_logs = db.query(ParsedLog).count()

    return {
        "application": {
            "name": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
            "debug": settings.debug,
        },
        "runtime": {
            "python_version": sys.version,
            "platform": platform.system(),
            "platform_version": platform.version()[:60],
            "architecture": platform.machine(),
            "java_version": _get_java_version(),
            "pyspark_version": _get_pyspark_version(),
        },
        "statistics": {
            "total_users": total_users,
            "total_uploaded_files": total_files,
            "total_parsed_logs": total_logs,
        },
        "configuration": {
            "upload_dir": settings.upload_dir,
            "max_upload_size_mb": settings.max_upload_size_mb,
            "allowed_extensions": settings.allowed_extensions,
            "log_level": settings.log_level,
            "cors_origins": settings.cors_origins,
        },
    }


def _get_pyspark_version() -> str:
    try:
        import pyspark
        return pyspark.__version__
    except ImportError:
        return "not installed"
