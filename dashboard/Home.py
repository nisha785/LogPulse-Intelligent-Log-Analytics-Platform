"""
dashboard/Home.py
──────────────────
LogPulse Dashboard — Home / Landing page.
Run with: streamlit run dashboard/Home.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from dashboard.utils.auth import init_session, is_logged_in, show_login_form, logout
from dashboard.utils.api_client import get_summary, get_my_files, get_alerts, get_system_health

st.set_page_config(
    page_title="LogPulse – Intelligent Log Analytics",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #16213e 0%, #1a1a2e 100%);
        border: 1px solid #e94560;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
    }
    .metric-value { font-size: 2.5rem; font-weight: 700; color: #e94560; }
    .metric-label { font-size: 0.85rem; color: #aaa; text-transform: uppercase; letter-spacing: 1px; }
    .status-healthy { color: #3dd56d; }
    .status-degraded { color: #e94560; }
    .alert-critical { color: #a29bfe; }
    .alert-high { color: #e94560; }
    .alert-medium { color: #e2b96f; }
    .alert-low { color: #74b9ff; }
    .sidebar-title { font-size: 1.4rem; font-weight: 700; color: #e94560; }
</style>
""", unsafe_allow_html=True)

init_session()


def render_sidebar():
    with st.sidebar:
        st.markdown('<p class="sidebar-title">🔍 LogPulse</p>', unsafe_allow_html=True)
        st.caption("Intelligent Log Analytics Platform")
        st.divider()
        if is_logged_in():
            st.success(f"👤 {st.session_state.get('username', 'User')}")
            if st.button("🚪 Logout", use_container_width=True):
                logout()
                st.rerun()
        st.divider()
        st.caption("📌 Navigation")
        st.page_link("Home.py", label="🏠 Home")
        st.page_link("pages/1_Overview.py", label="📊 Overview")
        st.page_link("pages/2_Analytics.py", label="📈 Analytics")
        st.page_link("pages/3_Alerts.py", label="🚨 Alerts")
        st.page_link("pages/4_Reports.py", label="📄 Reports")
        st.page_link("pages/5_System_Health.py", label="🖥️ System Health")
        st.divider()
        st.caption("⚡ Powered by Apache Spark")


render_sidebar()

if not is_logged_in():
    show_login_form()
    st.stop()

# ── Authenticated Home ────────────────────────────────────────────────────────

st.markdown("""
<div style='padding: 1rem 0;'>
    <h1 style='color:#e94560; margin:0;'>🔍 LogPulse Dashboard</h1>
    <p style='color:#aaa; margin-top:0.3rem;'>Welcome back, {}. Here's your log analytics overview.</p>
</div>
""".format(st.session_state.get("username", "User")), unsafe_allow_html=True)

st.divider()

# Quick stats row
with st.spinner("Loading analytics..."):
    summary = get_summary()
    alerts_data = get_alerts()
    files = get_my_files()

if summary:
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    metrics = [
        (c1, "Total Logs", summary.get("total_logs", 0), "#e94560"),
        (c2, "INFO", summary.get("info", 0), "#3dd56d"),
        (c3, "WARNING", summary.get("warning", 0), "#e2b96f"),
        (c4, "ERROR", summary.get("error", 0), "#e94560"),
        (c5, "DEBUG", summary.get("debug", 0), "#74b9ff"),
        (c6, "CRITICAL", summary.get("critical", 0), "#a29bfe"),
    ]
    for col, label, val, color in metrics:
        with col:
            st.markdown(
                f'<div class="metric-card">'
                f'<div class="metric-value" style="color:{color}">{val:,}</div>'
                f'<div class="metric-label">{label}</div></div>',
                unsafe_allow_html=True,
            )
else:
    st.warning("⚠️ Analytics unavailable — PySpark may be initialising. Refresh in a few seconds.")

st.divider()

col_a, col_b = st.columns(2)

# Alerts summary
with col_a:
    st.subheader("🚨 Alert Status")
    if alerts_data:
        sys_status = alerts_data.get("system_status", "UNKNOWN")
        total_alerts = alerts_data.get("total_alerts", 0)
        status_color = {"HEALTHY": "🟢", "WARNING": "🟡", "DEGRADED": "🔴", "CRITICAL": "🔴"}.get(sys_status, "⚪")
        st.metric("System Status", f"{status_color} {sys_status}")
        st.metric("Active Alerts", total_alerts)
        if alerts_data.get("alerts"):
            for alert in alerts_data["alerts"][:3]:
                sev = alert["severity"]
                icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🔵"}.get(sev, "⚪")
                st.markdown(f"{icon} **{alert['message']}** — `{sev}`")
        else:
            st.success("✅ No active alerts — system is healthy!")
    else:
        st.info("No alert data available yet.")

# Recent uploads
with col_b:
    st.subheader("📁 Recent Uploads")
    if files:
        for f in files[:5]:
            size_kb = round(f.get("file_size", 0) / 1024, 1)
            st.markdown(f"📄 **{f.get('original_filename', 'unknown')}** — {size_kb} KB")
    else:
        st.info("No files uploaded yet. Use the Upload API to add log files.")

st.divider()
st.caption("LogPulse v1.0.0 | Phase 4 Dashboard | Powered by FastAPI + PySpark + Streamlit")
