"""
dashboard/pages/5_System_Health.py
────────────────────────────────────
System Health page — backend status, resource usage, runtime info.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
from dashboard.utils.auth import init_session, is_logged_in, logout, show_login_form
from dashboard.utils.api_client import get_system_health, get_system_info

st.set_page_config(page_title="System Health | LogPulse", page_icon="🖥️", layout="wide")
init_session()

with st.sidebar:
    st.markdown("### 🔍 LogPulse")
    if is_logged_in():
        st.success(f"👤 {st.session_state.get('username')}")
        if st.button("🚪 Logout"):
            logout(); st.rerun()

if not is_logged_in():
    show_login_form(); st.stop()

st.title("🖥️ System Health")
st.caption("Real-time backend status, resource usage, and runtime configuration.")
st.divider()

if st.button("🔄 Refresh", use_container_width=False):
    st.rerun()

with st.spinner("Fetching system status..."):
    health = get_system_health()
    info = get_system_info()

if not health:
    st.error("❌ Cannot reach backend. Ensure FastAPI is running on http://localhost:8000"); st.stop()

# Overall status
overall = health.get("status", "unknown")
ts = health.get("timestamp", "")
uptime = health.get("uptime", "unknown")

STATUS_COLOR = {"healthy": "🟢", "degraded": "🔴", "unknown": "⚪"}
st.markdown(
    f"### {STATUS_COLOR.get(overall, '⚪')} System Status: **{overall.upper()}**  "
    f" | Uptime: `{uptime}`  | Last checked: `{ts}`"
)
st.divider()

# Component status cards
components = health.get("components", {})
db = components.get("database", {})
spark = components.get("spark", {})
java = components.get("java", {})

c1, c2, c3 = st.columns(3)
with c1:
    ok = db.get("status") == "connected"
    st.metric("🗄️ Database", "Connected ✅" if ok else "Unreachable ❌")
    if ok:
        st.caption(f"Host: `{db.get('host')}:{db.get('port')}`")
        st.caption(f"DB: `{db.get('name')}`")

with c2:
    ok = spark.get("status") == "available"
    st.metric("⚡ Apache Spark", "Available ✅" if ok else "Unavailable ❌")
    if ok:
        st.caption(f"PySpark: `{spark.get('pyspark_version', 'unknown')}`")

with c3:
    ok = java.get("status") == "available"
    st.metric("☕ Java", "Available ✅" if ok else "Unavailable ❌")
    if ok:
        st.caption(f"Version: `{java.get('version', 'unknown')}`")

st.divider()

# Resource usage
system = health.get("system", {})
memory = system.get("memory", {})
disk = system.get("disk", {})
cpu = system.get("cpu_percent", 0)

st.subheader("📊 Resource Usage")
r1, r2, r3 = st.columns(3)
with r1:
    mem_pct = memory.get("percent_used", 0)
    st.metric("🧠 Memory Used", f"{memory.get('used_gb', 0)} GB", f"{mem_pct}%")
    st.progress(min(mem_pct / 100, 1.0))
with r2:
    disk_pct = disk.get("percent_used", 0)
    st.metric("💾 Disk Used", f"{disk.get('used_gb', 0)} GB", f"{disk_pct}%")
    st.progress(min(disk_pct / 100, 1.0))
with r3:
    st.metric("🔲 CPU Usage", f"{cpu}%")
    st.progress(min(cpu / 100, 1.0))

# Runtime info
if info:
    st.divider()
    st.subheader("🔧 Runtime Information")
    col1, col2 = st.columns(2)
    with col1:
        rt = info.get("runtime", {})
        st.markdown(f"**Python:** `{rt.get('python_version', 'unknown')[:30]}`")
        st.markdown(f"**Platform:** `{rt.get('platform', 'unknown')} {rt.get('architecture', '')}`")
        st.markdown(f"**Java:** `{rt.get('java_version', 'unknown')}`")
        st.markdown(f"**PySpark:** `{rt.get('pyspark_version', 'unknown')}`")
    with col2:
        stats = info.get("statistics", {})
        st.markdown(f"**Total Users:** `{stats.get('total_users', 0)}`")
        st.markdown(f"**Uploaded Files:** `{stats.get('total_uploaded_files', 0)}`")
        st.markdown(f"**Parsed Logs:** `{stats.get('total_parsed_logs', 0)}`")
        cfg = info.get("configuration", {})
        st.markdown(f"**Max Upload Size:** `{cfg.get('max_upload_size_mb', 0)} MB`")
