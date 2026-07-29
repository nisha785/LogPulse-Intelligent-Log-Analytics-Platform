"""
app/models/parsed_log.py
─────────────────────────
SQLAlchemy ORM model for the ``parsed_logs`` table.

Each row represents a single log entry extracted from an uploaded file
by the Phase 2 log-parsing engine.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ParsedLog(Base):
    """
    One structured log entry parsed from an uploaded file.

    Columns
    -------
    id                : Auto-increment primary key.
    uploaded_file_id  : FK → uploaded_files.id (the source file).
    timestamp         : Exact datetime extracted from the log line.
    log_level         : Canonical log level (INFO / WARNING / ERROR / DEBUG / CRITICAL).
    service_name      : Name of the service that emitted this log entry.
    message           : Full log message text.
    created_at        : UTC timestamp when this record was persisted.
    """

    __tablename__ = "parsed_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    uploaded_file_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("uploaded_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),  # stored as the value extracted from the log line
        nullable=False,
        index=True,
    )

    log_level: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )

    service_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),   # stored as UTC; timezone=True requires MySQL tz tables
        default=lambda: datetime.utcnow(),
        nullable=False,
    )

    # ── Relationships ──────────────────────────────────────────────────────
    source_file: Mapped["UploadedFile"] = relationship(  # noqa: F821
        "UploadedFile",
        back_populates="parsed_logs",
        lazy="select",
    )

    def __repr__(self) -> str:
        return (
            f"<ParsedLog id={self.id} level={self.log_level!r} "
            f"service={self.service_name!r} file_id={self.uploaded_file_id}>"
        )
