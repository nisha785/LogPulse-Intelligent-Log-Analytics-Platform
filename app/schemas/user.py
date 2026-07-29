"""
app/schemas/user.py
────────────────────
Pydantic v2 schemas for User request / response payloads.

Naming convention:
  *Request  – inbound data (what the client sends)
  *Response – outbound data (what the API returns)
  *Internal – internal-only schema (not exposed in OpenAPI docs)
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


# ── Registration ──────────────────────────────────────────────────────────────

class UserRegisterRequest(BaseModel):
    """Payload required to create a new user account."""

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_\-]+$",
        examples=["john_doe"],
        description="Alphanumeric username (letters, digits, _ and - only).",
    )
    email: EmailStr = Field(
        ...,
        examples=["john@example.com"],
        description="Valid email address.",
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        examples=["S3cur3P@ssw0rd!"],
        description="Password (minimum 8 characters).",
    )

    @field_validator("username")
    @classmethod
    def username_to_lower(cls, v: str) -> str:
        return v.lower()


# ── Login ─────────────────────────────────────────────────────────────────────

class UserLoginRequest(BaseModel):
    """Credentials for obtaining a JWT access token."""

    username: str = Field(..., examples=["john_doe"])
    password: str = Field(..., examples=["S3cur3P@ssw0rd!"])


# ── Token ─────────────────────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    """JWT access token returned after successful authentication."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(
        description="Token lifetime in seconds."
    )


# ── User responses ────────────────────────────────────────────────────────────

class UserResponse(BaseModel):
    """Safe user representation — password hash is NEVER included."""

    model_config = {"from_attributes": True}

    id: int
    username: str
    email: EmailStr
    is_active: bool
    created_at: datetime


class UserMeResponse(UserResponse):
    """Extended profile returned for /auth/me — same as UserResponse for now."""
