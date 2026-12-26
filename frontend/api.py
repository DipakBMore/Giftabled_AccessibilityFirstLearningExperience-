import os

import requests
import streamlit as st

URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
SESSION_KEYS = ("token", "prefs", "features")


def end_session(notice=None):
    """Forget the login on this device. The notice is shown on the login page."""
    for key in SESSION_KEYS:
        st.session_state.pop(key, None)
    for key in list(st.session_state.keys()):
        if key.startswith(("selected_", "active_", "attempt_")):
            st.session_state.pop(key, None)
    if notice:
        st.session_state.notice = notice


def _error_text(response):
    try:
        detail = response.json().get("detail")
    except ValueError:
        detail = None
    if isinstance(detail, list):
        detail = "; ".join(str(item.get("msg", item)) for item in detail if isinstance(item, dict))
    return detail if isinstance(detail, str) and detail else "Something went wrong. Try again."


def request(method, path, *, params=None, json_body=None, data=None, files=None, timeout=120):
    """Send a request without sharing a connection pool across Streamlit sessions."""
    token = st.session_state.get("token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    kwargs = {"params": params, "timeout": timeout, "headers": headers}
    if files is not None or data is not None:
        kwargs["data"] = data
        kwargs["files"] = files
    elif json_body is not None:
        kwargs["json"] = json_body
    try:
        r = requests.request(method, URL + path, **kwargs)
    except requests.Timeout:
        st.error("The server took too long to reply. Wait a moment and refresh to check the status before retrying.")
        st.stop()
    except requests.ConnectionError:
        if method.upper() not in ("GET", "HEAD", "OPTIONS"):
            st.error("The connection was interrupted. Refresh the page to check the source status before trying again.")
        else:
            st.error("Cannot reach the back end. Check that it is running, then refresh the page.")
        st.stop()
    except requests.RequestException:
        st.error("Cannot reach the server. Start the back end, then try again.")
        st.stop()
    if r.status_code == 401 and token:
        end_session("Your session has ended. Please log in again.")
        st.rerun()
    if not r.ok:
        st.error(_error_text(r))
        st.stop()
    if not r.content:
        return {}
    try:
        return r.json()
    except ValueError:
        st.error("The server sent an unexpected reply. Try again.")
        st.stop()


def call(method, path, *, timeout=120, **payload):
    return request(method, path, json_body=payload or None, timeout=timeout)


def upload(path, *, files, data=None, timeout=600):
    return request("POST", path, files=files, data=data, timeout=timeout)


def load_features():
    features = request("GET", "/api/v1/accessibility/features")
    st.session_state.features = features
    return features
