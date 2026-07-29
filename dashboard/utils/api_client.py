"""
dashboard/utils/api_client.py
──────────────────────────────
HTTP client that communicates with the LogPulse FastAPI backend.
All dashboard pages import from here – no duplicate HTTP logic.
"""
from __future__ import annotations

import os
from typing import Any, Optional

import requests
import streamlit as st

BASE_URL = os.getenv("BACKEND_URL", "http://localhost:8000/api/v1")
TIMEOUT = 30


# ── Authentication ────────────────────────────────────────────────────────────

def login(username: str, password: str) -> Optional[str]:
    """Return the JWT access token, or None on failure."""
    try:
        resp = requests.post(
            f"{BASE_URL}/auth/login",
            json={"username": username, "password": password},
            timeout=TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.json().get("access_token")
        return None
    except requests.RequestException:
        return None


def register(username: str, email: str, password: str) -> tuple[bool, str]:
    """Register a new user. Returns (success, message)."""
    try:
        resp = requests.post(
            f"{BASE_URL}/auth/register",
            json={"username": username, "email": email, "password": password},
            timeout=TIMEOUT,
        )
        if resp.status_code == 201:
            return True, "Account created successfully!"
        detail = resp.json().get("detail", "Registration failed.")
        return False, str(detail)
    except requests.RequestException as e:
        return False, f"Connection error: {e}"


def _headers() -> dict[str, str]:
    token = st.session_state.get("token", "")
    return {"Authorization": f"Bearer {token}"}


# ── Analytics ─────────────────────────────────────────────────────────────────

def get_summary() -> Optional[dict]:
    try:
        r = requests.get(f"{BASE_URL}/analytics/summary", headers=_headers(), timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def get_services() -> Optional[list]:
    try:
        r = requests.get(f"{BASE_URL}/analytics/services", headers=_headers(), timeout=TIMEOUT)
        return r.json().get("services", []) if r.status_code == 200 else None
    except Exception:
        return None


def get_errors() -> Optional[list]:
    try:
        r = requests.get(f"{BASE_URL}/analytics/errors", headers=_headers(), timeout=TIMEOUT)
        return r.json().get("top_errors", []) if r.status_code == 200 else None
    except Exception:
        return None


def get_trends() -> Optional[list]:
    try:
        r = requests.get(f"{BASE_URL}/analytics/trends", headers=_headers(), timeout=TIMEOUT)
        return r.json().get("trends", []) if r.status_code == 200 else None
    except Exception:
        return None


def get_alerts() -> Optional[dict]:
    try:
        r = requests.get(f"{BASE_URL}/analytics/alerts", headers=_headers(), timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def get_distribution() -> Optional[list]:
    try:
        r = requests.get(f"{BASE_URL}/analytics/distribution", headers=_headers(), timeout=TIMEOUT)
        return r.json().get("distribution", []) if r.status_code == 200 else None
    except Exception:
        return None


def get_unique_services() -> Optional[dict]:
    try:
        r = requests.get(f"{BASE_URL}/analytics/unique-services", headers=_headers(), timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


# ── Logs ──────────────────────────────────────────────────────────────────────

def get_all_logs() -> list:
    try:
        r = requests.get(f"{BASE_URL}/logs/", headers=_headers(), timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else []
    except Exception:
        return []


def get_my_files() -> list:
    try:
        r = requests.get(f"{BASE_URL}/upload/my-files", headers=_headers(), timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else []
    except Exception:
        return []


# ── System ────────────────────────────────────────────────────────────────────

def get_system_health() -> Optional[dict]:
    try:
        r = requests.get(f"{BASE_URL}/system/health", timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def get_system_info() -> Optional[dict]:
    try:
        r = requests.get(f"{BASE_URL}/system/info", headers=_headers(), timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


# ── Reports ───────────────────────────────────────────────────────────────────

def download_csv() -> Optional[bytes]:
    try:
        r = requests.get(f"{BASE_URL}/reports/csv", headers=_headers(), timeout=120)
        return r.content if r.status_code == 200 else None
    except Exception:
        return None


def download_pdf() -> Optional[bytes]:
    try:
        r = requests.get(f"{BASE_URL}/reports/pdf", headers=_headers(), timeout=120)
        return r.content if r.status_code == 200 else None
    except Exception:
        return None
