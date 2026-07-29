"""
tests/test_health.py
─────────────────────
Unit tests for Health and System endpoints.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoint:
    """GET /api/v1/health/"""

    def test_health_returns_200(self, client: TestClient):
        resp = client.get("/api/v1/health/")
        assert resp.status_code == 200

    def test_health_has_required_fields(self, client: TestClient):
        resp = client.get("/api/v1/health/")
        data = resp.json()
        assert "status" in data
        assert "app_name" in data
        assert "version" in data
        assert "database" in data
        assert "environment" in data

    def test_health_status_value(self, client: TestClient):
        resp = client.get("/api/v1/health/")
        data = resp.json()
        assert data["status"] in ("healthy", "degraded")

    def test_health_protected_no_token(self, client: TestClient):
        resp = client.get("/api/v1/health/protected")
        assert resp.status_code in (401, 403)  # FastAPI HTTPBearer returns 403 with no credentials

    def test_health_protected_with_token(self, client: TestClient, auth_headers: dict):
        resp = client.get("/api/v1/health/protected", headers=auth_headers)
        assert resp.status_code == 200
        assert "message" in resp.json()


class TestSystemEndpoints:
    """GET /api/v1/system/health and /api/v1/system/info"""

    def test_system_health_public(self, client: TestClient):
        resp = client.get("/api/v1/system/health")
        assert resp.status_code == 200
        data = resp.json()
        assert "status" in data
        assert "components" in data
        assert "system" in data

    def test_system_health_components(self, client: TestClient):
        resp = client.get("/api/v1/system/health")
        comps = resp.json()["components"]
        assert "database" in comps
        assert "spark" in comps
        assert "java" in comps

    def test_system_health_memory_disk(self, client: TestClient):
        resp = client.get("/api/v1/system/health")
        system = resp.json()["system"]
        assert "memory" in system
        assert "disk" in system
        assert "cpu_percent" in system

    def test_system_info_no_token(self, client: TestClient):
        resp = client.get("/api/v1/system/info")
        assert resp.status_code in (401, 403)  # FastAPI HTTPBearer returns 403 with no credentials

    def test_system_info_with_token(self, client: TestClient, auth_headers: dict):
        resp = client.get("/api/v1/system/info", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "application" in data
        assert "runtime" in data
        assert "statistics" in data
