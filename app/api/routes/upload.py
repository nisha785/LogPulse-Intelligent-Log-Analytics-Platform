"""
app/api/routes/upload.py
─────────────────────────
File upload routes:
  POST /upload/         – upload a single .log / .txt / .csv file
  GET  /upload/my-files – list files uploaded by the current user
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, UploadFile, File, status
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.database.session import get_db
from app.models.user import User
from app.schemas.upload import UploadSuccessResponse, UploadedFileResponse
from app.services.upload_service import list_user_files, save_uploaded_file
from app.utils.dependencies import get_current_user

logger = get_logger(__name__)

router = APIRouter(prefix="/upload", tags=["File Upload"])


@router.post(
    "/",
    response_model=UploadSuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a log/text/CSV file",
    description=(
        "Upload a single file. Accepted types: ``.log``, ``.txt``, ``.csv``.\n\n"
        "- The file is written to the server's ``uploads/`` directory.\n"
        "- Metadata (filename, size, uploader, timestamp) is persisted in MySQL.\n"
        "- Requires a valid Bearer token."
    ),
)
async def upload_file(
    file: UploadFile = File(..., description="The file to upload (.log, .txt, or .csv)."),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UploadSuccessResponse:
    logger.info(
        "Upload initiated: filename=%s user_id=%d",
        file.filename,
        current_user.id,
    )
    record = await save_uploaded_file(file, uploader_id=current_user.id, db=db)
    return UploadSuccessResponse(
        message="File uploaded successfully.",
        file=UploadedFileResponse.model_validate(record),
    )


@router.get(
    "/my-files",
    response_model=list[UploadedFileResponse],
    status_code=status.HTTP_200_OK,
    summary="List files uploaded by the current user",
    description="Returns all files the authenticated user has uploaded, sorted newest first.",
)
def my_files(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UploadedFileResponse]:
    files = list_user_files(current_user.id, db)
    logger.debug("Listing %d files for user id=%d", len(files), current_user.id)
    return files  # type: ignore[return-value]
