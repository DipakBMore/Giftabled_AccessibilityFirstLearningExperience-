import streamlit as st
from frontend.api import call
from frontend.ui import LANGS, show, speak
from services.braille import braille
from services.speech import transcribe


def render():
    ss = st.session_state
    st.title("Braille translator")
    ss.setdefault("typed", "Hello students")
    if st.session_state.prefs.get("voice", True):
        clip = st.audio_input("Voice to text: record in English")
        if clip and st.button("Convert recording to text"):
            try:
                with st.spinner("Listening to your recording"):
                    ss.typed = transcribe(clip.getvalue())
            except Exception:
                st.error("Could not convert the recording. Try again or type instead.")
    text = st.text_area("Type or edit your text (English)", key="typed")
    if st.button("Text to voice", type="primary"):
        speak(text)
    st.subheader("Braille (Grade 1)")
    show(braille(text), "2.2rem")
    st.download_button("Download Braille", braille(text), "braille.txt")
