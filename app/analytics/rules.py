"""
app/analytics/rules.py
───────────────────────
Rule-based alert engine for LogPulse Phase 3.

Design principles
-----------------
- No machine learning – pure threshold comparisons.
- Each rule is a plain dict with an id, description, severity, and
  a callable condition that takes the summary dict.
- Easy to extend: add a new dict to ``ALERT_RULES``.
- Returns only triggered alerts; empty list means everything is healthy.

Alert severity levels (ascending)
----------------------------------
  LOW      – informational, can be monitored
  MEDIUM   – warrants attention
  HIGH     – requires prompt action
  CRITICAL – immediate action required
"""

from __future__ import annotations

from typing import Any

# ── Rule definitions ─────────────────────────────────────────────────────────
#
# Each rule is a dict with:
#   alert_id    : unique string identifier
#   severity    : LOW | MEDIUM | HIGH | CRITICAL
#   message     : short human-readable title
#   description : longer explanation including the threshold value
#   condition   : callable(summary: dict) -> bool
#
# The condition receives the output of ``run_summary_analytics`` which has
# keys: total_logs, info, warning, error, debug, critical.

ALERT_RULES: list[dict[str, Any]] = [
    {
        "alert_id": "HIGH_ERROR_RATE",
        "severity": "HIGH",
        "message": "High Error Rate",
        "description": "ERROR log count exceeds 10. Investigate error sources immediately.",
        "condition": lambda s: s.get("error", 0) > 10,
    },
    {
        "alert_id": "CRITICAL_SERVICE_FAILURE",
        "severity": "CRITICAL",
        "message": "Critical Service Failure",
        "description": "CRITICAL log count exceeds 3. One or more services may be failing.",
        "condition": lambda s: s.get("critical", 0) > 3,
    },
    {
        "alert_id": "HIGH_WARNING_VOLUME",
        "severity": "MEDIUM",
        "message": "High Warning Volume",
        "description": "WARNING log count exceeds 20. System may be under stress.",
        "condition": lambda s: s.get("warning", 0) > 20,
    },
    {
        "alert_id": "HIGH_TOTAL_LOG_VOLUME",
        "severity": "LOW",
        "message": "High Total Log Volume",
        "description": "Total log count exceeds 1000. Consider reviewing log verbosity.",
        "condition": lambda s: s.get("total_logs", 0) > 1000,
    },
    {
        "alert_id": "DEBUG_LOGS_IN_PRODUCTION",
        "severity": "LOW",
        "message": "Debug Logs Detected",
        "description": "DEBUG logs are present. Ensure DEBUG level is not enabled in production.",
        "condition": lambda s: s.get("debug", 0) > 0,
    },
    {
        "alert_id": "ERROR_DOMINANT",
        "severity": "HIGH",
        "message": "Error-Dominant Log Profile",
        "description": (
            "ERROR logs represent more than 30% of all logs. "
            "System health is degraded."
        ),
        "condition": lambda s: (
            s.get("total_logs", 0) > 0
            and (s.get("error", 0) / s["total_logs"]) > 0.30
        ),
    },
]


# ── Public API ────────────────────────────────────────────────────────────────

def evaluate_rules(summary: dict) -> list[dict]:
    """
    Evaluate all alert rules against an analytics summary.

    Parameters
    ----------
    summary : dict
        Output of ``analytics_service.run_summary_analytics()``.
        Expected keys: total_logs, info, warning, error, debug, critical.

    Returns
    -------
    list[dict]
        List of triggered alert dicts. Each dict contains:
        alert_id, severity, message, description.
        Returns an empty list when no thresholds are breached.
    """
    triggered: list[dict] = []

    for rule in ALERT_RULES:
        try:
            if rule["condition"](summary):
                triggered.append(
                    {
                        "alert_id": rule["alert_id"],
                        "severity": rule["severity"],
                        "message": rule["message"],
                        "description": rule["description"],
                    }
                )
        except Exception:
            # Never let a broken rule crash the alerts endpoint
            pass

    return triggered


def get_system_status(alerts: list[dict]) -> str:
    """
    Derive an overall system status string from the list of triggered alerts.

    Returns
    -------
    str
        "HEALTHY" | "WARNING" | "DEGRADED" | "CRITICAL"
    """
    if not alerts:
        return "HEALTHY"

    severities = {a["severity"] for a in alerts}
    if "CRITICAL" in severities:
        return "CRITICAL"
    if "HIGH" in severities:
        return "DEGRADED"
    if "MEDIUM" in severities:
        return "WARNING"
    return "HEALTHY"
