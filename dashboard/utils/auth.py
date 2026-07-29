"""
dashboard/utils/auth.py
────────────────────────
Streamlit login/logout session helpers.
"""
from __future__ import annotations

import streamlit as st
from dashboard.utils.api_client import login


def init_session() -> None:
    """Initialise session state keys on first run."""
    if "token" not in st.session_state:
        st.session_state["token"] = ""
    if "username" not in st.session_state:
        st.session_state["username"] = ""
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False


def is_logged_in() -> bool:
    return bool(st.session_state.get("logged_in") and st.session_state.get("token"))


def logout() -> None:
    st.session_state["token"] = ""
    st.session_state["username"] = ""
    st.session_state["logged_in"] = False


def show_login_form() -> None:
    """Render centered login form and return True if authenticated."""
    st.markdown(
        """
        <div style='text-align:center; padding: 2rem 0 1rem;'>
            <h1 style='color:#e94560; font-size:3rem;'>🔍 LogPulse</h1>
            <p style='color:#aaa; font-size:1.1rem;'>Intelligent Log Analytics Platform</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form", clear_on_submit=False):
            st.subheader("Sign In")
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Login", use_container_width=True)
            if submitted:
                if not username or not password:
                    st.error("Please enter both username and password.")
                else:
                    with st.spinner("Authenticating..."):
                        token = login(username, password)
                    if token:
                        st.session_state["token"] = token
                        st.session_state["username"] = username
                        st.session_state["logged_in"] = True
                        st.success(f"Welcome, {username}!")
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

        st.caption("Don't have an account? Register via the API or Swagger UI.")
