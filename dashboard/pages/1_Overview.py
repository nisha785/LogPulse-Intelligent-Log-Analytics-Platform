"""
dashboard/pages/1_Overview.py
──────────────────────────────
Overview page — KPIs, distribution pie, top services bar.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
from dashboard.utils.auth import init_session, is_logged_in, logout, show_login_form
from dashboard.utils.api_client import get_summary, get_distribution, get_services, get_my_files
from dashboard.utils.charts import level_pie_chart, services_bar_chart

st.set_page_config(page_title="Overview | LogPulse", page_icon="📊", layout="wide")
init_session()

with st.sidebar:
    st.markdown("### 🔍 LogPulse")
    if is_logged_in():
        st.success(f"👤 {st.session_state.get('username')}")
        if st.button("🚪 Logout"):
            logout(); st.rerun()

if not is_logged_in():
    show_login_form(); st.stop()

st.title("📊 Overview")
st.caption("High-level view of your log data at a glance.")
st.divider()

with st.spinner("Loading data..."):
    summary = get_summary()
    dist = get_distribution()
    services = get_services()
    files = get_my_files()

if not summary:
    st.error("⚠️ Analytics data unavailable. Ensure PySpark is running on the backend."); st.stop()

# KPI row
c1, c2, c3, c4 = st.columns(4)
c1.metric("📋 Total Logs", f"{summary['total_logs']:,}")
c2.metric("❌ Errors", f"{summary['error']:,}", delta=None)
c3.metric("⚠️ Warnings", f"{summary['warning']:,}")
c4.metric("📁 Uploaded Files", len(files) if files else 0)

st.divider()

col1, col2 = st.columns(2)
with col1:
    if dist:
        st.plotly_chart(level_pie_chart(dist), use_container_width=True)
    else:
        st.info("No distribution data available.")

with col2:
    if services:
        st.plotly_chart(services_bar_chart(services), use_container_width=True)
    else:
        st.info("No service data available.")

st.divider()
# Log level breakdown table
st.subheader("Log Level Breakdown")
if summary:
    import pandas as pd
    df = pd.DataFrame([
        {"Level": "INFO", "Count": summary["info"], "Color": "🟢"},
        {"Level": "WARNING", "Count": summary["warning"], "Color": "🟡"},
        {"Level": "ERROR", "Count": summary["error"], "Color": "🔴"},
        {"Level": "DEBUG", "Count": summary["debug"], "Color": "🔵"},
        {"Level": "CRITICAL", "Count": summary["critical"], "Color": "🟣"},
    ])
    total = summary["total_logs"] or 1
    df["Percentage"] = df["Count"].apply(lambda x: f"{x/total*100:.1f}%")
    st.dataframe(df[["Color", "Level", "Count", "Percentage"]], use_container_width=True, hide_index=True)
