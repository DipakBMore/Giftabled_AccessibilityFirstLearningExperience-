import streamlit as st
from frontend.api import call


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
        data = call("POST", "/login" if sign_in else "/register", email=email, password=password)
        st.session_state.token = data["token"]
        st.session_state.prefs = data["preferences"]
        st.rerun()
