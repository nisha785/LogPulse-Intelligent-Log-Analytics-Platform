"""
app/models/uploaded_file.py
────────────────────────────
SQLAlchemy ORM model for the ``uploaded_files`` table.
Stores file metadata; the actual binary is written to the filesystem.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class UploadedFile(Base):
    """
    Tracks metadata for every file uploaded through the LogPulse API.

    Columns
    -------
    id            : Auto-increment primary key.
    filename      : Original filename as supplied by the client.
    stored_name   : UUID-based name used for the file on disk (avoids collisions).
    file_path     : Relative path inside the uploads/ directory.
    file_size     : Size in bytes.
    content_type  : MIME type (e.g. text/plain, text/csv).
    upload_time   : UTC timestamp of the upload.
    uploaded_by   : FK → users.id – who uploaded this file.
    """

    __tablename__ = "uploaded_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content_type: Mapped[str] = mapped_column(String(100), nullable=True)
    upload_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(tz=timezone.utc),
        nullable=False,
    )
    uploaded_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # ── Relationships ──────────────────────────────────────────────────────
    uploader: Mapped["User"] = relationship(  # noqa: F821
        "User", back_populates="uploaded_files"
    )

    # Phase 2: one uploaded file can have many parsed log entries
    parsed_logs: Mapped[list["ParsedLog"]] = relationship(  # noqa: F821
        "ParsedLog",
        back_populates="source_file",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self) -> str:
        return (
            f"<UploadedFile id={self.id} filename={self.filename!r} "
            f"uploaded_by={self.uploaded_by}>"
        )
