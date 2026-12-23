import streamlit as st
from frontend.api import call
from frontend.ui import pref, speak


def render():
    data = call("GET", "/quiz")
    st.title("Quiz: the water cycle")
    st.caption("Sample question. " + ("No time limit for you." if pref("extra_time") else ""))
    question = data["question"]
    slow = pref("speed") == "Slow"
    if pref("auto_read"):
        speak(question, "en", slow)
    if st.button("Hear question"):
        speak(question, "en", slow)
    answer = st.radio(question, data["options"], index=None)
    if st.button("Check answer", type="primary"):
        if answer is None:
            st.warning("Choose an answer first.")
        elif call("POST", "/quiz", answer=answer)["correct"]:
            st.success("Correct.")
        else:
            st.error("Not yet. Try again.")
