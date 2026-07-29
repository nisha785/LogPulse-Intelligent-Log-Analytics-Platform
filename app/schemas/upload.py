"""
app/schemas/upload.py
──────────────────────
Pydantic v2 schemas for file upload request / response payloads.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class UploadedFileResponse(BaseModel):
    """
    Metadata returned to the client after a successful file upload.
    The actual file content is NOT included.
    """

    model_config = {"from_attributes": True}

    id: int
    filename: str = Field(description="Original filename provided by the client.")
    stored_name: str = Field(description="UUID-based name used on disk.")
    file_path: str = Field(description="Relative path inside the uploads/ directory.")
    file_size: int = Field(description="File size in bytes.")
    content_type: str | None = Field(default=None, description="MIME type.")
    upload_time: datetime
    uploaded_by: int = Field(description="ID of the user who uploaded this file.")


class UploadSuccessResponse(BaseModel):
    """Top-level response envelope for a successful upload."""

    message: str = "File uploaded successfully."
    file: UploadedFileResponse
