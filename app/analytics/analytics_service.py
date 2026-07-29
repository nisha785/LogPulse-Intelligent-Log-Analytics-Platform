"""
app/analytics/analytics_service.py
────────────────────────────────────
Phase 3 analytics service.

Architecture
------------
Each public function follows this pipeline:
  1. Read ``parsed_logs`` from MySQL via SQLAlchemy (reuses existing session).
  2. Convert the result to a Pandas DataFrame.
  3. Load the Pandas DataFrame into a Spark DataFrame.
  4. Execute analytics using the Spark DataFrame API.
  5. Collect results back to Python and return plain dicts/lists.

Why read via SQLAlchemy then hand off to Spark?
  - Avoids JDBC driver / JAR configuration complexity.
  - Reuses the existing, tested SQLAlchemy session infrastructure.
  - Analytics are still performed using PySpark DataFrame API (requirement met).

Spark session lifecycle
  - ``get_spark()`` returns a singleton; session is kept alive between calls.
  - ``stop_spark()`` is called from the FastAPI lifespan shutdown hook.

Fallback
  - If Spark is unavailable (Java not installed, PySpark not installed),
    ``SparkUnavailableError`` is raised and caught by the API layer,
    which returns HTTP 503 with a helpful message.
"""

from __future__ import annotations

import logging
from collections import Counter
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.analytics.spark_engine import SparkUnavailableError, get_spark
from app.core.logging import get_logger
from app.models.parsed_log import ParsedLog

logger = get_logger(__name__)


# ── Data loader ───────────────────────────────────────────────────────────────

def _load_dataframe(db: Session) -> "pyspark.sql.DataFrame":  # noqa: F821
    """
    Load all ``ParsedLog`` records from MySQL into a Spark DataFrame.

    Steps
    -----
    1. SQLAlchemy query → list of ORM objects.
    2. Build plain-Python list-of-dicts → Pandas DataFrame.
    3. Hand off to Spark via ``spark.createDataFrame(pandas_df)``.

    Returns a cached Spark DataFrame (``df.cache()``) ready for reuse
    within the same analytics call.
    """
    import pandas as pd

    spark = get_spark()

    logger.info("Loading parsed_logs into Spark DataFrame ...")

    records = db.query(
        ParsedLog.id,
        ParsedLog.uploaded_file_id,
        ParsedLog.timestamp,
        ParsedLog.log_level,
        ParsedLog.service_name,
        ParsedLog.message,
        ParsedLog.created_at,
    ).all()

    if not records:
        logger.info("parsed_logs table is empty – returning empty DataFrame.")
        # Return a properly schemed empty DataFrame
        empty = pd.DataFrame(
            columns=[
                "id", "uploaded_file_id", "timestamp",
                "log_level", "service_name", "message", "created_at",
            ]
        )
        return spark.createDataFrame(empty)

    rows = [
        {
            "id": r.id,
            "uploaded_file_id": r.uploaded_file_id,
            "timestamp": r.timestamp if r.timestamp else datetime.utcnow(),
            "log_level": r.log_level or "",
            "service_name": r.service_name or "",
            "message": r.message or "",
            "created_at": r.created_at if r.created_at else datetime.utcnow(),
        }
        for r in records
    ]

    df_pandas = pd.DataFrame(rows)
    df_pandas["timestamp"] = pd.to_datetime(df_pandas["timestamp"], errors="coerce")
    df_pandas["created_at"] = pd.to_datetime(df_pandas["created_at"], errors="coerce")

    spark_df = spark.createDataFrame(df_pandas)
    spark_df.cache()  # Cache for reuse in multi-operation calls

    logger.info("Loaded %d records into Spark DataFrame.", len(records))
    return spark_df


# ── Analytics functions ───────────────────────────────────────────────────────

def run_summary_analytics(db: Session) -> dict[str, int]:
    """
    Analytics 1–6: Total log count + per-level counts.

    Returns
    -------
    dict with keys: total_logs, info, warning, error, debug, critical
    """
    from pyspark.sql.functions import col, count, when

    df = _load_dataframe(db)
    total = df.count()

    if total == 0:
        return {
            "total_logs": 0, "info": 0, "warning": 0,
            "error": 0, "debug": 0, "critical": 0,
        }

    row = df.agg(
        count("*").alias("total"),
        count(when(col("log_level") == "INFO", True)).alias("info"),
        count(when(col("log_level") == "WARNING", True)).alias("warning"),
        count(when(col("log_level") == "ERROR", True)).alias("error"),
        count(when(col("log_level") == "DEBUG", True)).alias("debug"),
        count(when(col("log_level") == "CRITICAL", True)).alias("critical"),
    ).collect()[0]

    result = {
        "total_logs": int(row["total"]),
        "info":       int(row["info"]),
        "warning":    int(row["warning"]),
        "error":      int(row["error"]),
        "debug":      int(row["debug"]),
        "critical":   int(row["critical"]),
    }
    logger.info("Summary analytics complete: %s", result)
    return result


def run_service_analytics(db: Session) -> list[dict[str, Any]]:
    """
    Analytics 7 & 10: Top services by log count (descending).
    Also surfaces the single most active service.

    Returns
    -------
    list of dicts: [{service_name, log_count, rank}, ...]
    """
    from pyspark.sql.functions import col, count

    df = _load_dataframe(db)

    if df.count() == 0:
        return []

    rows = (
        df.groupBy("service_name")
        .agg(count("*").alias("log_count"))
        .orderBy(col("log_count").desc())
        .collect()
    )

    results = [
        {
            "rank": idx + 1,
            "service_name": r["service_name"],
            "log_count": int(r["log_count"]),
        }
        for idx, r in enumerate(rows)
    ]
    logger.info("Service analytics: %d services found.", len(results))
    return results


def run_error_analytics(db: Session) -> list[dict[str, Any]]:
    """
    Analytics 9: Most frequent ERROR messages.

    Returns
    -------
    list of dicts: [{message, occurrence}, ...] top 20 by frequency
    """
    from pyspark.sql.functions import col, count

    df = _load_dataframe(db)

    if df.count() == 0:
        return []

    rows = (
        df.filter(col("log_level") == "ERROR")
        .groupBy("message")
        .agg(count("*").alias("occurrence"))
        .orderBy(col("occurrence").desc())
        .limit(20)
        .collect()
    )

    results = [
        {"message": r["message"], "occurrence": int(r["occurrence"])}
        for r in rows
    ]
    logger.info("Error analytics: %d unique error messages found.", len(results))
    return results


def run_trends_analytics(db: Session) -> list[dict[str, Any]]:
    """
    Analytics 8: Log count grouped by day (ascending date order).

    Returns
    -------
    list of dicts: [{date, log_count}, ...]
    """
    from pyspark.sql.functions import col, count, to_date

    df = _load_dataframe(db)

    if df.count() == 0:
        return []

    rows = (
        df.withColumn("date", to_date(col("timestamp")))
        .groupBy("date")
        .agg(count("*").alias("log_count"))
        .orderBy(col("date").asc())
        .collect()
    )

    results = [
        {"date": str(r["date"]), "log_count": int(r["log_count"])}
        for r in rows
    ]
    logger.info("Trends analytics: %d daily buckets.", len(results))
    return results


def run_log_level_distribution(db: Session) -> list[dict[str, Any]]:
    """
    Analytics 11: Log level distribution with percentage.

    Returns
    -------
    list of dicts: [{log_level, count, percentage}, ...]
    """
    from pyspark.sql.functions import col, count

    df = _load_dataframe(db)
    total = df.count()

    if total == 0:
        return []

    rows = (
        df.groupBy("log_level")
        .agg(count("*").alias("count"))
        .orderBy(col("count").desc())
        .collect()
    )

    results = [
        {
            "log_level": r["log_level"],
            "count": int(r["count"]),
            "percentage": round((int(r["count"]) / total) * 100, 2),
        }
        for r in rows
    ]
    return results


def run_unique_services(db: Session) -> dict[str, Any]:
    """
    Analytics 12: Unique service count + list.

    Returns
    -------
    dict: {unique_count, services: [name, ...]}
    """
    from pyspark.sql.functions import col, countDistinct

    df = _load_dataframe(db)

    if df.count() == 0:
        return {"unique_count": 0, "services": []}

    unique_count = df.select(countDistinct("service_name")).collect()[0][0]
    service_names = [
        r["service_name"]
        for r in df.select("service_name").distinct().orderBy("service_name").collect()
    ]

    return {"unique_count": int(unique_count), "services": service_names}
