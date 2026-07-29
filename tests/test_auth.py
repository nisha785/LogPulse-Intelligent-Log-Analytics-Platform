"""
tests/test_auth.py
───────────────────
Unit tests for the Authentication module.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


class TestRegister:
    """POST /api/v1/auth/register"""

    def test_register_success(self, client: TestClient):
        payload = {
            "username": "newuser_test",
            "email": "newuser@test.com",
            "password": "SecurePass123!",
        }
        resp = client.post("/api/v1/auth/register", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "newuser_test"
        assert data["email"] == "newuser@test.com"
        assert "id" in data
        assert "password" not in data
        assert "password_hash" not in data

    def test_register_duplicate_username(self, client: TestClient):
        payload = {
            "username": "dupuser",
            "email": "dup1@test.com",
            "password": "Pass123!",
        }
        client.post("/api/v1/auth/register", json=payload)
        resp = client.post(
            "/api/v1/auth/register",
            json={"username": "dupuser", "email": "dup2@test.com", "password": "Pass123!"},
        )
        assert resp.status_code in (409, 400, 422)

    def test_register_invalid_email(self, client: TestClient):
        resp = client.post(
            "/api/v1/auth/register",
            json={"username": "baduser", "email": "not-an-email", "password": "Pass123!"},
        )
        assert resp.status_code == 422

    def test_register_missing_fields(self, client: TestClient):
        resp = client.post("/api/v1/auth/register", json={"username": "nopass"})
        assert resp.status_code == 422


class TestLogin:
    """POST /api/v1/auth/login"""

    def test_login_success(self, client: TestClient, registered_user: dict):
        resp = client.post(
            "/api/v1/auth/login",
            json={"username": registered_user["username"], "password": registered_user["password"]},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client: TestClient, registered_user: dict):
        resp = client.post(
            "/api/v1/auth/login",
            json={"username": registered_user["username"], "password": "WrongPass999!"},
        )
        assert resp.status_code == 401

    def test_login_unknown_user(self, client: TestClient):
        resp = client.post(
            "/api/v1/auth/login",
            json={"username": "nobody", "password": "anything"},
        )
        assert resp.status_code == 401

    def test_login_missing_fields(self, client: TestClient):
        resp = client.post("/api/v1/auth/login", json={"username": "test"})
        assert resp.status_code == 422


class TestProtectedEndpoint:
    """GET /api/v1/auth/me"""

    def test_me_authenticated(self, client: TestClient, auth_headers: dict, registered_user: dict):
        resp = client.get("/api/v1/auth/me", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == registered_user["username"]

    def test_me_no_token(self, client: TestClient):
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code in (401, 403)  # FastAPI HTTPBearer returns 403 with no credentials

    def test_me_invalid_token(self, client: TestClient):
        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer totally.invalid.token"},
        )
        assert resp.status_code in (401, 403)  # invalid token
