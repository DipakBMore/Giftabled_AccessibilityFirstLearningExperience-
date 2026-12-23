import os
import requests
import streamlit as st

URL = os.getenv("API_URL", "http://localhost:8000")
SESSION_KEYS = ("token", "prefs")


def end_session(notice=None):
    """Forget the login on this device. The notice is shown on the login page."""
    for key in SESSION_KEYS:
        st.session_state.pop(key, None)
    if notice:
        st.session_state.notice = notice


def _error_text(response):
    try:
        detail = response.json().get("detail")
    except ValueError:
        detail = None
    return detail if isinstance(detail, str) else "Something went wrong. Try again."


def call(method, path, **data):
    token = st.session_state.get("token")
    try:
        r = requests.request(method, URL + path, json=data or None, timeout=15,
                             headers={"Authorization": f"Bearer {token}"} if token else {})
    except requests.RequestException:
        st.error("Cannot reach the server. Start the back end, then try again.")
        st.stop()
    if r.status_code == 401 and token:
        # The login has expired or was ended elsewhere: go back to the login page
        end_session("Your session has ended. Please log in again.")
        st.rerun()
    if r.status_code == 422:
        st.error("Check your details: the email needs at least 3 characters, and the password 8 to 100.")
        st.stop()
    if not r.ok:
        st.error(_error_text(r))
        st.stop()
    try:
        return r.json()
    except ValueError:
        st.error("The server sent an unexpected reply. Try again.")
        st.stop()
