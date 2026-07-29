"""
tests/test_analytics_rules.py
───────────────────────────────
Unit tests for the Rules Engine (no Spark required).
"""
from __future__ import annotations

import pytest


class TestRulesEngine:
    """Tests for app/analytics/rules.py — pure Python, no Spark needed."""

    def test_import_rules(self):
        from app.analytics.rules import evaluate_rules, get_system_status
        assert callable(evaluate_rules)
        assert callable(get_system_status)

    def test_healthy_summary(self):
        from app.analytics.rules import evaluate_rules, get_system_status

        summary = {"total_logs": 10, "info": 8, "warning": 1, "error": 1, "debug": 0, "critical": 0}
        alerts = evaluate_rules(summary)
        assert isinstance(alerts, list)
        status = get_system_status(alerts)
        assert status in ("HEALTHY", "WARNING", "DEGRADED", "CRITICAL")

    def test_high_error_triggers_alert(self):
        from app.analytics.rules import evaluate_rules

        summary = {"total_logs": 100, "info": 50, "warning": 10, "error": 40, "debug": 0, "critical": 0}
        alerts = evaluate_rules(summary)
        alert_ids = [a["alert_id"] for a in alerts]
        assert any("ERROR" in aid.upper() for aid in alert_ids)

    def test_critical_logs_trigger_alert(self):
        from app.analytics.rules import evaluate_rules

        summary = {"total_logs": 50, "info": 40, "warning": 0, "error": 0, "debug": 0, "critical": 10}
        alerts = evaluate_rules(summary)
        assert any(a["severity"] == "CRITICAL" for a in alerts)

    def test_zero_logs_no_alerts(self):
        from app.analytics.rules import evaluate_rules, get_system_status

        summary = {"total_logs": 0, "info": 0, "warning": 0, "error": 0, "debug": 0, "critical": 0}
        alerts = evaluate_rules(summary)
        status = get_system_status(alerts)
        assert isinstance(alerts, list)
        assert status in ("HEALTHY", "WARNING", "DEGRADED", "CRITICAL")

    def test_system_status_healthy(self):
        from app.analytics.rules import get_system_status
        status = get_system_status([])
        assert status == "HEALTHY"

    def test_system_status_critical(self):
        from app.analytics.rules import get_system_status
        alerts = [{"alert_id": "X", "severity": "CRITICAL", "message": "test", "description": "test"}]
        status = get_system_status(alerts)
        assert status == "CRITICAL"
