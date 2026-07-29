"""
app/services/upload_service.py
───────────────────────────────
Business logic for validating and persisting uploaded files.

Phase 1 scope:
  - Validate file extension and size.
  - Write the file to disk using a UUID-based stored name.
  - Persist file metadata in the ``uploaded_files`` table.
"""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import FileTooLargeException, UnsupportedFileTypeException
from app.core.logging import get_logger
from app.models.uploaded_file import UploadedFile

logger = get_logger(__name__)

# Ensure the upload directory exists at import time
_UPLOAD_DIR = Path(settings.upload_dir)
_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _get_extension(filename: str) -> str:
    """Return the lower-case file extension including the leading dot."""
    return Path(filename).suffix.lower()


async def save_uploaded_file(
    file: UploadFile,
    uploader_id: int,
    db: Session,
) -> UploadedFile:
    """
    Validate, store, and record an uploaded file.

    Parameters
    ----------
    file:
        The ``UploadFile`` object received from FastAPI.
    uploader_id:
        Primary key of the authenticated user performing the upload.
    db:
        Active SQLAlchemy session.

    Returns
    -------
    UploadedFile
        The persisted metadata ORM instance.

    Raises
    ------
    UnsupportedFileTypeException
        If the file extension is not in the allowed set.
    FileTooLargeException
        If the file content exceeds ``MAX_UPLOAD_SIZE_MB``.
    """
    original_name: str = file.filename or "unknown"
    extension = _get_extension(original_name)

    # ── Extension check ────────────────────────────────────────────────────
    if extension not in settings.allowed_extensions_set:
        raise UnsupportedFileTypeException(
            extension=extension,
            allowed=settings.allowed_extensions_set,
        )

    # ── Read content & size check ──────────────────────────────────────────
    content: bytes = await file.read()
    file_size = len(content)

    if file_size > settings.max_upload_size_bytes:
        raise FileTooLargeException(limit_mb=settings.max_upload_size_mb)

    # ── Build a unique stored filename ─────────────────────────────────────
    stored_name = f"{uuid.uuid4().hex}{extension}"
    file_path = _UPLOAD_DIR / stored_name

    # ── Write to disk ──────────────────────────────────────────────────────
    with open(file_path, "wb") as fp:
        fp.write(content)

    logger.info(
        "File written to disk: stored_name=%s size=%d bytes uploader_id=%d",
        stored_name,
        file_size,
        uploader_id,
    )

    # ── Persist metadata ───────────────────────────────────────────────────
    record = UploadedFile(
        filename=original_name,
        stored_name=stored_name,
        file_path=str(file_path),
        file_size=file_size,
        content_type=file.content_type,
        uploaded_by=uploader_id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    logger.info("File metadata saved: id=%d filename=%s", record.id, record.filename)
    return record


def list_user_files(uploader_id: int, db: Session) -> list[UploadedFile]:
    """Return all files uploaded by the given user, newest first."""
    return (
        db.query(UploadedFile)
        .filter(UploadedFile.uploaded_by == uploader_id)
        .order_by(UploadedFile.upload_time.desc())
        .all()
    )
