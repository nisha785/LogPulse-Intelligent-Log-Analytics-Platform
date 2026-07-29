"""
app/api/routes/reports.py
──────────────────────────
Phase 4 – Report generation endpoints.

Routes
------
  GET /api/v1/reports/csv   – download analytics summary as CSV
  GET /api/v1/reports/pdf   – download analytics summary as PDF
"""
from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.analytics.analytics_service import (
    run_error_analytics,
    run_service_analytics,
    run_summary_analytics,
    run_trends_analytics,
)
from app.analytics.spark_engine import SparkUnavailableError
from app.core.logging import get_logger
from app.database.session import get_db
from app.models.user import User
from app.utils.dependencies import get_current_user

logger = get_logger(__name__)
router = APIRouter(prefix="/reports", tags=["Reports (Phase 4)"])


def _spark_503(exc: SparkUnavailableError) -> StreamingResponse:
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=503,
        content={"detail": str(exc), "hint": "PySpark is unavailable. Ensure Java 17 is installed."},
    )


# ── GET /reports/csv ──────────────────────────────────────────────────────────

@router.get(
    "/csv",
    status_code=status.HTTP_200_OK,
    summary="Download analytics report as CSV",
    description=(
        "Generates a CSV report containing log summary, top services, "
        "top errors, and daily trends. Requires a valid Bearer token."
    ),
)
def download_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    logger.info("CSV report requested by user_id=%d", current_user.id)
    try:
        summary = run_summary_analytics(db)
        services = run_service_analytics(db)
        errors = run_error_analytics(db)
        trends = run_trends_analytics(db)
    except SparkUnavailableError as exc:
        return _spark_503(exc)  # type: ignore[return-value]

    output = io.StringIO()
    writer = csv.writer(output)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Summary section
    writer.writerow(["LogPulse Analytics Report", ts])
    writer.writerow([])
    writer.writerow(["=== LOG SUMMARY ==="])
    writer.writerow(["Metric", "Count"])
    for key, val in summary.items():
        writer.writerow([key.replace("_", " ").title(), val])

    # Top Services
    writer.writerow([])
    writer.writerow(["=== TOP SERVICES ==="])
    writer.writerow(["Rank", "Service Name", "Log Count"])
    for svc in services:
        writer.writerow([svc["rank"], svc["service_name"], svc["log_count"]])

    # Top Errors
    writer.writerow([])
    writer.writerow(["=== TOP ERROR MESSAGES ==="])
    writer.writerow(["Message", "Occurrences"])
    for err in errors[:20]:
        writer.writerow([err["message"], err["occurrence"]])

    # Daily Trends
    writer.writerow([])
    writer.writerow(["=== DAILY TRENDS ==="])
    writer.writerow(["Date", "Log Count"])
    for t in trends:
        writer.writerow([t["date"], t["log_count"]])

    output.seek(0)
    filename = f"logpulse_report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ── GET /reports/pdf ──────────────────────────────────────────────────────────

@router.get(
    "/pdf",
    status_code=status.HTTP_200_OK,
    summary="Download analytics report as PDF",
    description=(
        "Generates a PDF report with log summary, top services, "
        "error distribution, and trends table. Requires a valid Bearer token."
    ),
)
def download_pdf(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    logger.info("PDF report requested by user_id=%d", current_user.id)
    try:
        summary = run_summary_analytics(db)
        services = run_service_analytics(db)
        errors = run_error_analytics(db)
        trends = run_trends_analytics(db)
    except SparkUnavailableError as exc:
        return _spark_503(exc)  # type: ignore[return-value]

    try:
        pdf_bytes = _build_pdf(summary, services, errors, trends)
    except Exception as exc:
        logger.error("PDF generation failed: %s", exc)
        from fastapi.responses import JSONResponse
        return JSONResponse(  # type: ignore[return-value]
            status_code=500,
            content={"detail": f"PDF generation failed: {exc}"},
        )

    filename = f"logpulse_report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _build_pdf(
    summary: dict,
    services: list,
    errors: list,
    trends: list,
) -> bytes:
    """Build a PDF report using ReportLab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable,
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title", parent=styles["Title"],
        fontSize=20, spaceAfter=6, textColor=colors.HexColor("#1a1a2e"),
    )
    h2_style = ParagraphStyle(
        "H2", parent=styles["Heading2"],
        fontSize=13, spaceBefore=14, spaceAfter=6,
        textColor=colors.HexColor("#16213e"),
    )
    normal = styles["Normal"]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    story = [
        Paragraph("LogPulse Analytics Report", title_style),
        Paragraph(f"Generated: {ts}", normal),
        HRFlowable(width="100%", color=colors.HexColor("#e94560")),
        Spacer(1, 0.4 * cm),
    ]

    # Summary table
    story.append(Paragraph("Log Level Summary", h2_style))
    sum_data = [["Metric", "Count"]] + [
        [k.replace("_", " ").title(), str(v)] for k, v in summary.items()
    ]
    story.append(_make_table(sum_data))
    story.append(Spacer(1, 0.5 * cm))

    # Top Services
    if services:
        story.append(Paragraph("Top Services by Log Volume", h2_style))
        svc_data = [["Rank", "Service", "Log Count"]] + [
            [str(s["rank"]), s["service_name"], str(s["log_count"])]
            for s in services[:10]
        ]
        story.append(_make_table(svc_data))
        story.append(Spacer(1, 0.5 * cm))

    # Top Errors
    if errors:
        story.append(Paragraph("Top Error Messages", h2_style))
        err_data = [["Message", "Occurrences"]] + [
            [e["message"][:70], str(e["occurrence"])] for e in errors[:10]
        ]
        story.append(_make_table(err_data))
        story.append(Spacer(1, 0.5 * cm))

    # Daily Trends
    if trends:
        story.append(Paragraph("Daily Log Trends", h2_style))
        trend_data = [["Date", "Log Count"]] + [
            [t["date"], str(t["log_count"])] for t in trends
        ]
        story.append(_make_table(trend_data))

    doc.build(story)
    return buf.getvalue()


def _make_table(data: list[list[str]]) -> Any:
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle

    t = Table(data, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16213e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f4f8")]),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t
