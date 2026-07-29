"""
app/core/exceptions.py
──────────────────────
Custom exception classes for LogPulse.

All exceptions derive from ``LogPulseException`` so callers can catch the
entire family with a single except clause if needed.
"""

from __future__ import annotations

from fastapi import HTTPException, status


# ── Base ─────────────────────────────────────────────────────────────────────

class LogPulseException(Exception):
    """Root exception for all application-specific errors."""

    def __init__(self, message: str = "An unexpected error occurred.") -> None:
        super().__init__(message)
        self.message = message


# ── Auth ─────────────────────────────────────────────────────────────────────

class CredentialsException(HTTPException):
    """Raised when JWT validation fails or the token is missing."""

    def __init__(self, detail: str = "Could not validate credentials.") -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"},
        )


class UserAlreadyExistsException(HTTPException):
    """Raised when a registration attempt uses a duplicate username/email."""

    def __init__(self, field: str = "user") -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A {field} with the provided details already exists.",
        )


class InvalidCredentialsException(HTTPException):
    """Raised when login credentials are incorrect."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ── Upload ────────────────────────────────────────────────────────────────────

class UnsupportedFileTypeException(HTTPException):
    """Raised when an upload has a disallowed extension."""

    def __init__(self, extension: str, allowed: set[str]) -> None:
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"File type '{extension}' is not allowed. "
                f"Accepted types: {', '.join(sorted(allowed))}."
            ),
        )


class FileTooLargeException(HTTPException):
    """Raised when an uploaded file exceeds the configured size limit."""

    def __init__(self, limit_mb: int) -> None:
        super().__init__(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {limit_mb} MB.",
        )


# ── General ───────────────────────────────────────────────────────────────────

class ResourceNotFoundException(HTTPException):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str = "Resource") -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{resource} not found.",
        )


class DatabaseException(LogPulseException):
    """Wraps unexpected database-level errors."""
