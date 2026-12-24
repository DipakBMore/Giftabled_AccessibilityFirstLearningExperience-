import streamlit as st
from frontend.api import call
from frontend.resources import resources_panel
from frontend.ui import LANGS, SPEECH_LANG, pref, show, speak, speech_highlight


def render():
    data = call("GET", "/lesson")
    title, text = data["title"], data["text"]
    st.title(title)
    if pref("simple"):
        text = text.replace(". ", ".\n\n")
    tag = "en-IN" if text.isascii() else SPEECH_LANG[pref("lang")]
    lang = "en" if text.isascii() else LANGS[pref("lang")]
    slow = pref("speed") == "Slow"

    if pref("highlight") or pref("live_transcript"):
        # Browser voice with word highlighting and/or the live sentence panel
        speech_highlight(text, tag, 0.8 if slow else 1.0, pref("highlight"), pref("live_transcript"),
                         pref("auto_read"))
    else:
        show(text)
        if pref("auto_read"):
            speak(text, lang, slow)
        if st.button("Read aloud", type="primary"):
            speak(text, lang, slow)

    if pref("captions"):
        with st.expander("Transcript"):
            show(text)
    if pref("lang") != "English":
        st.caption("Translation is not built yet, so the lesson is shown in its original language.")
    resources_panel("lesson")
