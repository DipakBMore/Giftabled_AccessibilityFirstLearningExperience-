import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from frontend.api import call, end_session
from frontend.commands import voice_command_box
from frontend.handsfree import hands_free_box
from frontend.ui import apply_settings, page_helpers, pref
from frontend.views import activities, braille, dashboard, lesson, login, notebooks, quiz, settings, sources

st.set_page_config(page_title="LearnAble", layout="wide")
logged_in = "token" in st.session_state
apply_settings()
page_helpers(logged_in)
if logged_in and not st.session_state.get("user_id"):
    st.session_state.user_id = call("GET", "/api/v1/auth/me")["user_id"]
if logged_in and pref("voice_commands") and pref("hands_free"):
    hands_free_box(pref("voice_confirm"))

if not logged_in:
    st.navigation([st.Page(login.render, title="Log in", url_path="login")]).run()
else:
    with st.sidebar:
        if st.button("Log out"):
            call("POST", "/api/v1/auth/logout")
            end_session()
            st.rerun()
    items = [
        ("home", dashboard, "Home"), ("notebooks", notebooks, "Notebooks"),
        ("lesson", lesson, "Lessons"), ("sources", sources, "My Sources"),
        ("activities", activities, "Activities"), ("quiz", quiz, "Quizzes"),
        ("braille", braille, "Braille"), ("settings", settings, "Settings"),
    ]
    st.session_state.pages = {key: st.Page(view.render, title=title, url_path=key, default=key == "home")
                              for key, view, title in items}
    if pref("voice_commands"):
        voice_command_box(st.session_state.pages)
    st.navigation(list(st.session_state.pages.values())).run()
