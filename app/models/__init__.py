# app/models/__init__.py
# Import all models here so that Alembic's autogenerate can discover them
# when it imports this package via Base.metadata.
from app.models.user import User
from app.models.uploaded_file import UploadedFile
from app.models.parsed_log import ParsedLog  # Phase 2

__all__ = ["User", "UploadedFile", "ParsedLog"]

