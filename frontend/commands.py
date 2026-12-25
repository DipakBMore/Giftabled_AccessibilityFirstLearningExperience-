import hashlib

import streamlit as st
from frontend.ui import pref
from services.speech import transcribe
from services.voice_commands import match_command


def _route(heard):
    """Match a spoken or typed command and keep it pending until it runs or is cancelled."""
    match = match_command(heard)
    st.session_state.pending = {"heard": heard, "match": match} if match else None
    if not match:
        st.warning(f'Heard "{heard}", which is not a command.')


def voice_command_box(pages):
    """Sidebar box: say a page name, confirm it if the setting is on, then go there."""
    with st.sidebar:
        st.markdown("**Voice commands**")
        st.caption('Say a page name, such as "Lessons", "Quizzes" or "Settings".')
        clip = st.audio_input("Say a command", key="command_clip")
        if clip is not None:
            data = clip.getvalue()
            digest = hashlib.sha1(data).hexdigest()
            if digest != st.session_state.get("command_digest"):
                st.session_state.command_digest = digest
                try:
                    heard = transcribe(data, ".wav")
                except Exception as exc:
                    heard = ""
                    st.error(f"Could not understand that. Details: {exc}")
                if heard:
                    _route(heard)
        with st.form("typed_command", clear_on_submit=True):
            typed = st.text_input("Or type a command", placeholder="for example Lessons")
            if st.form_submit_button("Go") and typed.strip():
                _route(typed.strip())
        pending = st.session_state.get("pending")
        if not pending:
            return
        key, label = pending["match"]
        if not pref("voice_confirm"):
            st.session_state.pending = None
            st.switch_page(pages[key])
        st.write(f'Heard "{pending["heard"]}". Go to {label}?')
        yes, no = st.columns(2)
        if yes.button("Yes", key="command_yes"):
            st.session_state.pending = None
            st.switch_page(pages[key])
        if no.button("No", key="command_no"):
            st.session_state.pending = None
            st.rerun()
