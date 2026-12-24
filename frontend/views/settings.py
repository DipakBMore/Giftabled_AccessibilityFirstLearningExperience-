import streamlit as st
from frontend.api import call
from services.preferences import CHOICES, DEFAULTS


def render():
    P = {**DEFAULTS, **st.session_state.prefs}
    st.title("Accessibility settings")
    st.write("Related settings are kept in one box. Choose what you need, then save.")
    with st.form("settings"):
        c1, c2, c3 = st.columns(3)

        with c1:
            with st.container(border=True):
                st.subheader("Reading and listening")
                auto_read = st.checkbox("Read lessons and questions aloud automatically", value=P["auto_read"])
                captions = st.checkbox("Show transcripts", value=P["captions"])
                live = st.checkbox("Show live transcript while speaking", value=P["live_transcript"])
                highlight = st.checkbox("Highlight the text being read aloud", value=P["highlight"])
                speed = st.selectbox("Speech speed", CHOICES["speed"], index=CHOICES["speed"].index(P["speed"]))
            with st.container(border=True):
                st.subheader("Voice")
                voice = st.checkbox("Voice input (speak instead of typing)", value=P["voice"])
                voice_cmd = st.checkbox("Voice commands on or off", value=P["voice_commands"])
                confirm = st.checkbox("Confirm each voice command before it runs", value=P["voice_confirm"])
                hands = st.checkbox("Hands-free listening (no recording; Chrome or Edge)", value=P["hands_free"])

        with c2:
            with st.container(border=True):
                st.subheader("Screen reader")
                hover = st.checkbox("Read hovered or focused controls aloud", value=P["sr_hover"])
                describe = st.checkbox("Describe images and icons", value=P["sr_describe"])
            with st.container(border=True):
                st.subheader("Keyboard navigation")
                focus = st.checkbox("Stronger focus outline", value=P["kb_focus"])
                skip = st.checkbox("Skip-to-content link", value=P["kb_skip"])
                shortcuts = st.checkbox("Keyboard shortcuts on or off", value=P["kb_shortcuts"],
                                        help="Alt with H, L, Q, B, S or T opens a page.")
            with st.container(border=True):
                st.subheader("Learning")
                simple = st.checkbox("Simplified screens and extra quiz time", value=P["simple"] and P["extra_time"],
                                     help="One sentence per line, and no time limit on quizzes.")

        with c3:
            with st.container(border=True):
                st.subheader("Multilingual support")
                ui_lang = st.selectbox("Interface language", CHOICES["ui_lang"],
                                       index=CHOICES["ui_lang"].index(P["ui_lang"]),
                                       help="Saved now. The page text is not translated yet.")
                lang = st.selectbox("Content language", CHOICES["lang"], index=CHOICES["lang"].index(P["lang"]))
                translate = st.checkbox("Lesson translation beside the original", value=P["translate"],
                                        help="Saved now. Translation is not built yet.")
                script_font = st.checkbox("Font for Devanagari and Kannada", value=P["script_font"])
            with st.container(border=True):
                st.subheader("Visual comfort")
                dys = st.checkbox("Dyslexia-friendly font", value=P["dys_font"])
                spacing = st.checkbox("Extra line and letter spacing", value=P["spacing"])
                motion = st.checkbox("Reduce motion", value=P["motion"])
                colourblind = st.checkbox("Colour-blind-friendly colours", value=P["colourblind"])
            with st.container(border=True):
                st.subheader("Display")
                vision = st.checkbox("High contrast and large text", value=P["contrast"] and P["large"])

        if st.form_submit_button("Save settings", type="primary"):
            new = {
                "auto_read": auto_read, "captions": captions, "live_transcript": live,
                "highlight": highlight, "speed": speed,
                "voice": voice, "voice_commands": voice_cmd, "voice_confirm": confirm, "hands_free": hands,
                "sr_hover": hover, "sr_describe": describe,
                "kb_focus": focus, "kb_skip": skip, "kb_shortcuts": shortcuts,
                "ui_lang": ui_lang, "lang": lang, "translate": translate, "script_font": script_font,
                "dys_font": dys, "spacing": spacing, "motion": motion, "colourblind": colourblind,
                "contrast": vision, "large": vision,
                "simple": simple, "extra_time": simple,
            }
            st.session_state.prefs = call("PUT", "/preferences", **new)
            st.rerun()
