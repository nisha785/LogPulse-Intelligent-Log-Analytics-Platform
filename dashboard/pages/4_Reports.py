"""
dashboard/pages/4_Reports.py
──────────────────────────────
Reports page — CSV and PDF download buttons.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from datetime import datetime, timezone
import streamlit as st
from dashboard.utils.auth import init_session, is_logged_in, logout, show_login_form
from dashboard.utils.api_client import download_csv, download_pdf

st.set_page_config(page_title="Reports | LogPulse", page_icon="📄", layout="wide")
init_session()

with st.sidebar:
    st.markdown("### 🔍 LogPulse")
    if is_logged_in():
        st.success(f"👤 {st.session_state.get('username')}")
        if st.button("🚪 Logout"):
            logout(); st.rerun()

if not is_logged_in():
    show_login_form(); st.stop()

st.title("📄 Reports")
st.caption("Generate and download analytics reports in CSV or PDF format.")
st.divider()

st.info(
    "Reports are generated in real-time from the current state of your parsed log data. "
    "They include: **Summary**, **Top Services**, **Top Errors**, and **Daily Trends**."
)

col1, col2 = st.columns(2)

with col1:
    st.subheader("📊 CSV Report")
    st.markdown(
        "Machine-readable CSV export. Includes all analytics sections "
        "separated by headers. Open in Excel, Google Sheets, or any BI tool."
    )
    if st.button("⬇️ Download CSV Report", use_container_width=True):
        with st.spinner("Generating CSV report..."):
            csv_bytes = download_csv()
        if csv_bytes:
            ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            st.download_button(
                label="💾 Click here to save CSV",
                data=csv_bytes,
                file_name=f"logpulse_report_{ts}.csv",
                mime="text/csv",
                use_container_width=True,
            )
            st.success("✅ CSV report ready!")
        else:
            st.error("❌ Failed to generate CSV. Ensure the backend is running and PySpark is available.")

with col2:
    st.subheader("📑 PDF Report")
    st.markdown(
        "Professional PDF report with formatted tables and headers. "
        "Ideal for sharing with stakeholders or archiving."
    )
    if st.button("⬇️ Download PDF Report", use_container_width=True):
        with st.spinner("Generating PDF report (this may take a few seconds)..."):
            pdf_bytes = download_pdf()
        if pdf_bytes:
            ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            st.download_button(
                label="💾 Click here to save PDF",
                data=pdf_bytes,
                file_name=f"logpulse_report_{ts}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
            st.success("✅ PDF report ready!")
        else:
            st.error("❌ Failed to generate PDF. Ensure ReportLab is installed and PySpark is running.")

st.divider()
st.subheader("📋 What's Included in Each Report")
st.markdown("""
| Section | CSV | PDF |
|---------|-----|-----|
| Log Level Summary | ✅ | ✅ |
| Top 10 Services by Volume | ✅ | ✅ |
| Top 20 Error Messages | ✅ | ✅ |
| Daily Log Trends | ✅ | ✅ |
| Visual Charts | ❌ | ❌ |
| Formatted Tables | ✅ | ✅ |
""")
