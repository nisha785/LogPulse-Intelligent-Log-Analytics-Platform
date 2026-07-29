"""
dashboard/pages/3_Alerts.py
────────────────────────────
Alerts page — rule-based alert evaluation results.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
from dashboard.utils.auth import init_session, is_logged_in, logout, show_login_form
from dashboard.utils.api_client import get_alerts

st.set_page_config(page_title="Alerts | LogPulse", page_icon="🚨", layout="wide")
init_session()

with st.sidebar:
    st.markdown("### 🔍 LogPulse")
    if is_logged_in():
        st.success(f"👤 {st.session_state.get('username')}")
        if st.button("🚪 Logout"):
            logout(); st.rerun()

if not is_logged_in():
    show_login_form(); st.stop()

st.title("🚨 Alerts")
st.caption("Rule-based threshold alerts evaluated against your current log data.")
st.divider()

with st.spinner("Evaluating alert rules..."):
    alert_data = get_alerts()

if not alert_data:
    st.error("⚠️ Could not fetch alert data. PySpark may be starting up. Refresh in a few seconds."); st.stop()

# System status banner
sys_status = alert_data.get("system_status", "UNKNOWN")
total_alerts = alert_data.get("total_alerts", 0)
summary = alert_data.get("summary", {})

STATUS_CONFIG = {
    "HEALTHY": ("✅", "success", "System is operating normally. No threshold violations detected."),
    "WARNING": ("⚠️", "warning", "Low-severity alerts detected. Monitor closely."),
    "DEGRADED": ("🔴", "error", "High-severity alerts detected. Immediate attention required."),
    "CRITICAL": ("🚨", "error", "Critical alerts! One or more services may be failing."),
}

icon, msg_type, desc = STATUS_CONFIG.get(sys_status, ("⚪", "info", "Status unknown."))
getattr(st, msg_type)(f"{icon} **System Status: {sys_status}** — {desc}")

st.divider()

# KPIs
c1, c2, c3, c4 = st.columns(4)
c1.metric("🚨 Active Alerts", total_alerts)
c2.metric("📋 Total Logs", summary.get("total_logs", 0))
c3.metric("❌ Errors", summary.get("error", 0))
c4.metric("🔴 Critical", summary.get("critical", 0))

st.divider()

# Alert list
alerts = alert_data.get("alerts", [])
if alerts:
    st.subheader(f"Active Alerts ({len(alerts)})")
    SEV_ICON = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🔵"}
    for alert in alerts:
        sev = alert.get("severity", "LOW")
        icon = SEV_ICON.get(sev, "⚪")
        with st.expander(f"{icon} [{sev}] {alert.get('message', 'Alert')}", expanded=(sev in ("CRITICAL", "HIGH"))):
            st.markdown(f"**Alert ID:** `{alert.get('alert_id', 'N/A')}`")
            st.markdown(f"**Severity:** `{sev}`")
            st.markdown(f"**Description:** {alert.get('description', 'No description.')}")
else:
    st.success("✅ **No active alerts.** All thresholds are within normal operating parameters.")

st.divider()
st.subheader("📋 Alert Rule Reference")
rules = [
    ("HIGH_ERROR_RATE", "HIGH", "ERROR count > 10"),
    ("CRITICAL_SERVICE_FAILURE", "CRITICAL", "CRITICAL count > 3"),
    ("HIGH_WARNING_VOLUME", "MEDIUM", "WARNING count > 20"),
    ("HIGH_TOTAL_LOG_VOLUME", "LOW", "Total logs > 1,000"),
    ("DEBUG_LOGS_IN_PRODUCTION", "LOW", "DEBUG count > 0"),
    ("ERROR_DOMINANT", "HIGH", "ERROR% > 30% of all logs"),
]
import pandas as pd
rules_df = pd.DataFrame(rules, columns=["Rule ID", "Severity", "Condition"])
st.dataframe(rules_df, use_container_width=True, hide_index=True)
