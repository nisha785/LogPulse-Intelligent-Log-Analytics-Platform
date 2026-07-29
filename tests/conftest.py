"""
tests/conftest.py
──────────────────
Shared pytest fixtures for the LogPulse test suite.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.database.session import get_db
from app.main import app

# ── In-memory SQLite DB for tests ─────────────────────────────────────────────
SQLITE_URL = "sqlite:///./test_logpulse.db"

engine = create_engine(
    SQLITE_URL,
    connect_args={"check_same_thread": False},
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    """Create all tables once per test session."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def db():
    """Per-test database session."""
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def client(db):
    """FastAPI test client with DB override."""
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def registered_user(client) -> dict:
    """Register a test user and return its data."""
    payload = {
        "username": "testuser_fixture",
        "email": "fixture@logpulse.com",
        "password": "TestPass123!",
    }
    resp = client.post("/api/v1/auth/register", json=payload)
    if resp.status_code == 409:  # already exists
        pass
    return payload


@pytest.fixture()
def auth_headers(client, registered_user) -> dict:
    """Return Authorization headers for the test user."""
    resp = client.post(
        "/api/v1/auth/login",
        json={
            "username": registered_user["username"],
            "password": registered_user["password"],
        },
    )
    token = resp.json().get("access_token", "")
    return {"Authorization": f"Bearer {token}"}
