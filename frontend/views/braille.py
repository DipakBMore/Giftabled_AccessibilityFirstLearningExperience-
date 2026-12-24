import re

import streamlit as st
from frontend.ui import pref, show, speak
from services.braille import braille, braille_pdf, text_to_braille
from services.speech import transcribe


def render():
    ss = st.session_state
    st.title("Braille translator")
    ss.setdefault("typed", "Hello students")
    if pref("voice"):
        clip = st.audio_input("Voice to text: record in English")
        if clip and st.button("Convert recording to text"):
            try:
                with st.spinner("Listening to your recording"):
                    heard = transcribe(clip.getvalue())
                if heard.strip():
                    ss.typed = heard
                else:
                    st.warning("No speech was heard. Hold the record button longer and speak clearly, or type instead.")
            except Exception as exc:
                st.error(f"Could not convert the recording ({exc}). Try again or type instead.")
    text = st.text_area("Type or edit your text (English)", key="typed")
    mode = st.radio(
        "Conversion style",
        ["Standard UEB (Grade 1)", "Simple letter mapping"],
        horizontal=True,
        key="braille_mode",
    )
    if st.button("Text to voice", type="primary"):
        speak(text)
    converted = braille(text) if mode == "Standard UEB (Grade 1)" else text_to_braille(text)
    st.subheader("Braille (Grade 1)")
    show(converted, "2.2rem")
    col_txt, col_pdf = st.columns(2)
    with col_txt:
        st.download_button("Download Braille (.txt)", converted, "braille.txt")
    with col_pdf:
        title = st.text_input("PDF file name", value="braille", key="braille_pdf_title")
        safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_") or "braille"
        st.download_button(
            "Download Braille PDF",
            braille_pdf(converted, safe_title),
            f"{safe_title}.pdf",
            mime="application/pdf",
        )
