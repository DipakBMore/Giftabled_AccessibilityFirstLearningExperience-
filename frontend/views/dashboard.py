import streamlit as st
from frontend.api import call
from frontend.ui import show


def render():
    PAGES = st.session_state.pages
    notebooks = call("GET", "/api/v1/notebooks")
    activities = call("GET", "/api/v1/activities")
    mine = [n for n in notebooks if n["status"] == "ready"] or notebooks
    current = mine[0] if mine else None
    st.title("Hello, student")
    a, b, c = st.columns(3)
    with a.container(border=True):
        st.subheader("Continue learning")
        st.write(current["notebook_title"] if current else "Create a notebook to begin.")
        if st.button("Resume lesson", type="primary", disabled=current is None):
            if current:
                st.session_state.selected_notebook = current["notebook_id"]
                st.switch_page(PAGES["lesson"])
    with b.container(border=True):
        st.subheader("Next quiz")
        quiz = next((act for act in activities if act["status"] == "published"), None)
        st.write(quiz["activity_title"] if quiz else "No published activities yet.")
        if st.button("Start quiz", disabled=quiz is None):
            if quiz:
                st.session_state.selected_activity = quiz["activity_id"]
                st.switch_page(PAGES["quiz"])
    with c.container(border=True):
        st.subheader("Add your own material")
        st.write("Add text, a website link or a document to a notebook.")
        if st.button("Add a source"):
            st.switch_page(PAGES["sources"])
