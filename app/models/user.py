"""
app/models/user.py
──────────────────
SQLAlchemy ORM model for the ``users`` table.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class User(Base):
    """
    Represents an authenticated user of the LogPulse platform.

    Columns
    -------
    id            : Auto-increment primary key.
    username      : Unique, case-sensitive display name (max 50 chars).
    email         : Unique email address used for login (max 255 chars).
    password_hash : bcrypt hash of the user's password. Never stored in plain text.
    is_active     : Soft-disable a user without deleting the record.
    created_at    : UTC timestamp of account creation (set automatically).
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(tz=timezone.utc),
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────────────────
    uploaded_files: Mapped[list["UploadedFile"]] = relationship(  # noqa: F821
        "UploadedFile",
        back_populates="uploader",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username!r}>"
