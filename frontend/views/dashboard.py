import streamlit as st
from frontend.api import call
from frontend.ui import LANGS, show, speak


def render():
    PAGES = st.session_state.pages
    title = call("GET", "/lesson")["title"]
    st.title("Hello, student")
    a, b, c = st.columns(3)
    with a.container(border=True):
        st.subheader("Continue learning")
        st.write(title)
        if st.button("Resume lesson", type="primary"):
            st.switch_page(PAGES["lesson"])
    with b.container(border=True):
        st.subheader("Next quiz")
        st.write("The water cycle, 5 questions")
        if st.button("Start quiz"):
            st.switch_page(PAGES["quiz"])
    with c.container(border=True):
        st.subheader("Add your own material")
        st.write("Upload a file and turn it into a lesson.")
        if st.button("Add a source"):
            st.switch_page(PAGES["sources"])
