"""
dashboard/pages/2_Analytics.py
────────────────────────────────
Analytics page — trends, errors, searchable log table.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
import streamlit as st
from dashboard.utils.auth import init_session, is_logged_in, logout, show_login_form
from dashboard.utils.api_client import get_trends, get_errors, get_all_logs, get_services
from dashboard.utils.charts import trends_line_chart, errors_bar_chart

st.set_page_config(page_title="Analytics | LogPulse", page_icon="📈", layout="wide")
init_session()

with st.sidebar:
    st.markdown("### 🔍 LogPulse")
    if is_logged_in():
        st.success(f"👤 {st.session_state.get('username')}")
        if st.button("🚪 Logout"):
            logout(); st.rerun()

if not is_logged_in():
    show_login_form(); st.stop()

st.title("📈 Analytics")
st.caption("Deep-dive analytics powered by Apache PySpark.")
st.divider()

with st.spinner("Loading analytics data..."):
    trends = get_trends()
    errors = get_errors()
    logs = get_all_logs()
    services = get_services()

# Trends chart
st.subheader("📅 Daily Log Volume Trend")
if trends:
    st.plotly_chart(trends_line_chart(trends), use_container_width=True)
else:
    st.info("No trend data available yet. Upload and parse some log files first.")

st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("❌ Top Error Messages")
    if errors:
        st.plotly_chart(errors_bar_chart(errors), use_container_width=True)
    else:
        st.info("No error messages found.")

with col2:
    st.subheader("📊 Service Activity")
    if services:
        svc_df = pd.DataFrame(services)
        st.dataframe(
            svc_df[["rank", "service_name", "log_count"]].rename(
                columns={"rank": "Rank", "service_name": "Service", "log_count": "Log Count"}
            ),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No service data available.")

st.divider()

# Searchable log table
st.subheader("🔍 Search & Filter Logs")
if logs:
    df_logs = pd.DataFrame(logs)

    col_kw, col_svc, col_lvl = st.columns(3)
    with col_kw:
        keyword = st.text_input("Keyword", placeholder="Search in message...")
    with col_svc:
        svc_options = ["All"] + sorted(df_logs["service_name"].dropna().unique().tolist())
        selected_svc = st.selectbox("Service", svc_options)
    with col_lvl:
        lvl_options = ["All"] + sorted(df_logs["log_level"].dropna().unique().tolist())
        selected_lvl = st.selectbox("Log Level", lvl_options)

    filtered = df_logs.copy()
    if keyword:
        filtered = filtered[filtered["message"].str.contains(keyword, case=False, na=False)]
    if selected_svc != "All":
        filtered = filtered[filtered["service_name"] == selected_svc]
    if selected_lvl != "All":
        filtered = filtered[filtered["log_level"] == selected_lvl]

    st.caption(f"Showing {len(filtered):,} of {len(df_logs):,} logs")
    display_cols = [c for c in ["timestamp", "log_level", "service_name", "message"] if c in filtered.columns]
    st.dataframe(filtered[display_cols].head(200), use_container_width=True, hide_index=True)
else:
    st.info("No parsed logs found. Upload a file and trigger parsing via the API.")
