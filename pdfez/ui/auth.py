"""Optional password gate. Set PDFEZ_PASSWORD (env var or .streamlit/secrets.toml) to enable.

Hardening: constant-time comparison, growing delay after each wrong guess, and a
temporary lock-out after 5 failures in a session.
"""
import hashlib
import hmac
import os
import time

import streamlit as st

MAX_TRIES = 5
LOCK_SECONDS = 60


def _configured_password() -> str | None:
    pw = os.environ.get("PDFEZ_PASSWORD")
    if pw:
        return pw
    try:
        return st.secrets.get("PDFEZ_PASSWORD")
    except Exception:
        return None


def _digest(value: str) -> bytes:
    return hashlib.sha256(value.encode()).digest()


def require_login() -> None:
    """Call at the top of app.py. Stops the script until the user is signed in."""
    expected = _configured_password()
    if not expected:
        return  # open mode (fine for local use)
    if st.session_state.get("authed"):
        return

    st.markdown("## 🔒 PDFez")
    st.caption("This PDFez server is password protected.")
    locked_until = st.session_state.get("locked_until", 0)
    if time.time() < locked_until:
        st.error(f"Too many attempts. Try again in {int(locked_until - time.time())} seconds.")
        st.stop()

    with st.form("login"):
        pw = st.text_input("Password", type="password")
        ok = st.form_submit_button("Sign in")
    if ok:
        if hmac.compare_digest(_digest(pw), _digest(expected)):
            st.session_state.authed = True
            st.session_state.fails = 0
            st.rerun()
        fails = st.session_state.get("fails", 0) + 1
        st.session_state.fails = fails
        time.sleep(min(2 ** fails, 8))
        if fails >= MAX_TRIES:
            st.session_state.locked_until = time.time() + LOCK_SECONDS
            st.session_state.fails = 0
        st.error("Wrong password.")
    st.stop()
