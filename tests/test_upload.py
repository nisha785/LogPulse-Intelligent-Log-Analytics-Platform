"""
tests/test_upload.py
─────────────────────
Unit tests for File Upload endpoints.
"""
from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient


class TestUploadEndpoints:
    """POST /api/v1/upload/ and GET /api/v1/upload/my-files"""

    def test_upload_requires_auth(self, client: TestClient):
        resp = client.post("/api/v1/upload/", files={"file": ("test.log", b"test content", "text/plain")})
        assert resp.status_code == 401

    def test_upload_valid_log_file(self, client: TestClient, auth_headers: dict):
        log_content = (
            "2024-01-15 10:00:00 INFO AuthService User logged in successfully\n"
            "2024-01-15 10:01:00 ERROR PaymentService Payment failed: timeout\n"
            "2024-01-15 10:02:00 WARNING OrderService High queue depth detected\n"
        )
        resp = client.post(
            "/api/v1/upload/",
            headers=auth_headers,
            files={"file": ("sample.log", log_content.encode(), "text/plain")},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert "message" in data
        assert "file" in data
        assert data["file"]["original_filename"] == "sample.log"

    def test_upload_txt_file(self, client: TestClient, auth_headers: dict):
        resp = client.post(
            "/api/v1/upload/",
            headers=auth_headers,
            files={"file": ("logs.txt", b"2024-01-01 10:00:00 INFO SvcA Hello", "text/plain")},
        )
        assert resp.status_code == 201

    def test_upload_invalid_extension(self, client: TestClient, auth_headers: dict):
        resp = client.post(
            "/api/v1/upload/",
            headers=auth_headers,
            files={"file": ("malware.exe", b"binary stuff", "application/octet-stream")},
        )
        assert resp.status_code in (400, 415, 422)

    def test_list_my_files_requires_auth(self, client: TestClient):
        resp = client.get("/api/v1/upload/my-files")
        assert resp.status_code == 401

    def test_list_my_files_returns_list(self, client: TestClient, auth_headers: dict):
        resp = client.get("/api/v1/upload/my-files", headers=auth_headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
