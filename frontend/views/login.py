import streamlit as st
from frontend.api import call, load_features


def render():
    st.title("Welcome")
    if notice := st.session_state.pop("notice", None):
        st.info(notice)
    with st.form("login"):
        email = st.text_input("Email")
        password = st.text_input("Password (8 characters or more)", type="password")
        a, b = st.columns(2)
        sign_in = a.form_submit_button("Log in", type="primary")
        sign_up = b.form_submit_button("Create account")
    if sign_in or sign_up:
        data = call("POST", "/api/v1/auth/login" if sign_in else "/api/v1/auth/register",
                    email=email, password=password)
        st.session_state.token = data["token"]
        st.session_state.prefs = call("GET", "/api/v1/accessibility/preferences")
        st.session_state.user_id = call("GET", "/api/v1/auth/me")["user_id"]
        load_features()
        st.rerun()
