import streamlit as st
from frontend.api import call
from frontend.resources import resources_panel
from frontend.ui import LANGS, show, speak
from services.extract import extract


def render():
    ss = st.session_state
    st.title("Add a learning source")
    file = st.file_uploader("Upload a file", type=["txt", "pdf", "docx", "pptx", "xlsx", "mp3", "wav", "m4a", "mp4"])
    link = st.text_input("Or paste a link (web, video, OneDrive, SharePoint)")
    if st.button("Convert for me", type="primary"):
        if file:
            try:
                with st.spinner("Converting"):
                    text = extract(file).strip()
                if text:
                    ss.converted = (file.name, text)
                else:
                    ss.pop("converted", None)
                    st.warning("No text found. Scanned pages need text recognition, which is not built yet.")
            except Exception:
                ss.pop("converted", None)
                st.error("Could not read this file. Check that it opens on your computer and try again.")
        elif link:
            st.info("Link conversion is not built yet. Download the file and upload it here.")
        else:
            st.warning("Choose a file first.")
    if "converted" in ss:
        name, text = ss.converted
        st.subheader("Review before using")
        text = st.text_area("Correct any mistakes", text, height=250, key=f"review_{name}")
        if st.button("Use as my lesson"):
            call("POST", "/lesson", title=name, text=text)
            st.switch_page(ss.pages["lesson"])
    resources_panel("sources")
