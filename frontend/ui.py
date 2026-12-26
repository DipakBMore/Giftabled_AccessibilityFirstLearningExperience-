import html
import json
import re

import streamlit as st
import streamlit.components.v1 as components
from frontend.keyboard_nav import KEYBOARD_NAV_JS
from frontend.voice_hover import VOICE_HOVER_JS
from services.preferences import DEFAULTS
from services.speech import text_to_audio

LANGS = {"English": "en", "हिन्दी": "hi", "ಕನ್ನಡ": "kn"}
SPEECH_LANG = {"English": "en-IN", "हिन्दी": "hi-IN", "ಕನ್ನಡ": "kn-IN"}

# Black, yellow and white theme: black background, white text, yellow borders on every control.
THEME = """
.stApp,.stApp header,[data-testid=stHeader],[data-testid=stSidebar],[data-testid=stBottom]{background:#000!important}
.stApp,.stApp *{color:#fff}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{color:#FFD400!important}
a{color:#FFD400!important;text-decoration:underline}
[data-testid=stSidebar]{border-right:3px solid #FFD400}
button,[data-baseweb=select]>div,[data-baseweb=input] input,textarea,input[type=text],input[type=password]{background:#000!important;color:#fff!important;border:2px solid #FFD400!important}
button{min-height:3rem;font-weight:700}
button:hover{background:#FFD400!important;color:#000!important}
[data-testid=stVerticalBlockBorderWrapper],[data-testid=stExpander],[data-testid=stAlert],[data-testid=stForm]{border:2px solid #FFD400!important;background:#000!important}
[data-testid=stExpander] summary{color:#FFD400!important;font-weight:700}
div[role=radiogroup] label>div:first-child,[data-testid=stCheckbox] div[role=checkbox]{border:2px solid #FFD400!important;background:#000!important}
[data-testid=stSlider] [role=slider]{background:#FFD400!important}
[data-baseweb=popover] ul,[data-baseweb=menu],[role=listbox]{background:#000!important;border:2px solid #FFD400}
[data-baseweb=popover] li,[role=option]{background:#000!important;color:#fff!important}
[role=option][aria-selected=true]{background:#FFD400!important;color:#000!important}
"""

TEXT_SELECTORS = ".stApp p,.stApp li,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp button,.stApp input,.stApp textarea"


def pref(key):
    """Current value of a setting, falling back to its default."""
    return st.session_state.get("prefs", {}).get(key, DEFAULTS[key])


def _iframe(markup, height):
    # st.iframe is used when this Streamlit version has it; components.html is the older way
    if hasattr(st, "iframe"):
        st.iframe(markup, height=height)
    else:
        components.html(markup, height=height)


def apply_settings():
    fonts, families = [], []
    if pref("dys_font"):
        fonts.append("family=Atkinson+Hyperlegible:wght@400;700")
        families.append("'Atkinson Hyperlegible'")
    if pref("script_font"):
        fonts += ["family=Noto+Sans+Devanagari:wght@400;700", "family=Noto+Sans+Kannada:wght@400;700"]
        families += ["'Noto Sans Devanagari'", "'Noto Sans Kannada'"]
    css = ""
    if fonts:
        css += "@import url('https://fonts.googleapis.com/css2?" + "&".join(fonts) + "&display=swap');"
    if families:
        css += TEXT_SELECTORS + "{font-family:" + ",".join(families) + ",sans-serif!important}"
    if pref("large"):
        css += "html{font-size:19px}"
    if pref("contrast"):
        css += THEME
    css += ":focus-visible{outline:" + ("6px solid #fff" if pref("kb_focus") else "2px solid #FFD400") + "!important;outline-offset:3px}"
    if pref("spacing"):
        css += ".stApp p,.stApp li,.stApp label{letter-spacing:.06em;word-spacing:.12em;line-height:1.9}"
    if pref("motion"):
        css += "*,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}"
    if pref("colourblind"):
        css += ("[data-testid=stAlertContentSuccess]{color:#56B4E9!important}"
                "[data-testid=stAlertContentError]{color:#E69F00!important}")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


HELPER_JS = r"""
<script>
(function () {
  var P = window.parent, doc = P.document, flags = __FLAGS__;
  var NAMES = {h: 'Home', n: 'Notebooks', l: 'Lessons', q: 'Quizzes', a: 'Activities', b: 'Braille', s: 'My Sources', t: 'Settings'};
  // The settings are read from a hidden element that every page run rewrites, so they are never stale.
  function currentFlags() {
    var el = doc.getElementById('lal-flags');
    if (el && el.getAttribute('data-flags')) {
      try { return JSON.parse(el.getAttribute('data-flags')); } catch (err) { }
    }
    return flags;
  }
  function shortcut(e) {
    if (!currentFlags().shortcuts || !e.altKey) { return; }
    var name = NAMES[(e.key || '').toLowerCase()];
    if (!name) { return; }
    var links = doc.querySelectorAll('[data-testid=stSidebarNavLink]');
    for (var i = 0; i < links.length; i++) {
      if (links[i].textContent.indexOf(name) !== -1) { e.preventDefault(); links[i].click(); return; }
    }
  }
  // Installed once per page. It calls the newest run's functions, because the frame that first
  // installed it can be replaced on a later run.
  P.__lalShortcut = shortcut;
  if (!P.__lalListeners) {
    P.__lalListeners = true;
    doc.addEventListener('keydown', function (e) { P.__lalShortcut(e); }, true);
  }
  var skip = doc.getElementById('lal-skip');
  if (!flags.skip) {
    if (skip) { skip.remove(); }
  } else if (!skip) {
    skip = doc.createElement('a');
    skip.id = 'lal-skip';
    skip.href = '#';
    skip.textContent = 'Skip to content';
    skip.setAttribute('style', 'position:fixed;top:8px;left:8px;z-index:99999;background:#000;color:#FFD400;border:3px solid #FFD400;border-radius:8px;padding:8px 12px;font-weight:700;transform:translateY(-200%)');
    skip.addEventListener('focus', function () { skip.style.transform = 'translateY(0)'; });
    skip.addEventListener('blur', function () { skip.style.transform = 'translateY(-200%)'; });
    skip.addEventListener('click', function (e) {
      e.preventDefault();
      var heading = doc.querySelector('[data-testid=stMain] h1, [data-testid=stMain] h2');
      if (heading) { heading.setAttribute('tabindex', '-1'); heading.focus(); }
    });
    doc.body.appendChild(skip);
  }
})();
</script>
"""


VOICE_LOADER = r"""
<script>
(function () {
  var doc = window.parent.document;
  if (doc.getElementById('lal-voice-script')) { return; }
  var s = doc.createElement('script');
  s.id = 'lal-voice-script';
  s.textContent = __CODE__;
  doc.head.appendChild(s);
})();
</script>
"""


VOICE_KEYS_LOADER = r"""
<script>
(function () {
  var doc = window.parent.document;
  if (doc.getElementById('lal-keynav-script')) { return; }
  var s = doc.createElement('script');
  s.id = 'lal-keynav-script';
  s.textContent = __CODE__;
  doc.head.appendChild(s);
})();
</script>
"""


def page_helpers(logged_in):
    """Browser helpers: skip link, Alt shortcuts, keyboard navigation, and hover reading."""
    settings = {
        "skip": logged_in and pref("kb_skip"),
        "shortcuts": logged_in and pref("kb_shortcuts"),
        "hover": logged_in and pref("sr_hover"),
        "describe": logged_in and pref("sr_describe"),
        "kb_nav": logged_in and pref("kb_nav"),
    }
    # The page keeps the current settings in a hidden element, which the hover/keyboard scripts read on each action.
    st.markdown('<div id="lal-flags" data-flags="' + html.escape(json.dumps(settings)) + '" style="display:none"></div>',
                unsafe_allow_html=True)
    # Hover reading and key-nav run as page scripts; the helper frame only handles skip link and shortcuts.
    helper_flags = {**settings, "hover": False, "describe": False}
    # The markup depends only on the settings, so the helper frame is rebuilt only when a setting changes.
    # Rebuilding it on every run made each click slower. The scripts are guarded, so they are safe to run again.
    markup = (VOICE_LOADER.replace("__CODE__", json.dumps(VOICE_HOVER_JS))
              + VOICE_KEYS_LOADER.replace("__CODE__", json.dumps(KEYBOARD_NAV_JS))
              + HELPER_JS.replace("__FLAGS__", json.dumps(helper_flags)))
    _iframe(markup, height=1)


def show(text, size="1.1rem"):
    # Escaped, so uploaded text can never run as HTML
    st.markdown(f'<div style="font-size:{size};line-height:1.7;white-space:pre-wrap">{html.escape(text)}</div>',
                unsafe_allow_html=True)


PAGE_RULE = (".lal-page { background:#000000; color:#ffffff; border:3px solid #FFD400; "
             "font-family:Georgia,Cambria,'Times New Roman',serif; font-size:1.15rem; line-height:1.75; "
             "width:100%; box-sizing:border-box; margin:12px 0 24px; padding:40px 48px; border-radius:8px; text-align:left; }")
PAGE_STYLE = f"<style>{PAGE_RULE}</style>"


def page(text, font_px=18):
    """Show one lesson page as a box, like a PDF or Word page. Newlines become line breaks."""
    body = html.escape(text).replace("\n", "<br>")
    st.markdown(PAGE_STYLE + f'<div class="lal-page" style="font-size:{font_px}px">{body}</div>',
                unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def _audio(text, lang, slow):
    return text_to_audio(text, lang, slow)


def speak(text, lang="en", slow=False):
    """Read aloud with server-made speech (gTTS). Needs internet."""
    try:
        st.audio(_audio(text, lang, slow), format="audio/mp3", autoplay=True)
    except Exception:
        st.error("Could not create audio. Check your internet connection.")


SPEECH_JS = r"""
<script>
(function () {
  var TEXT = __TEXT__, SENT = __SENT__, LANG = __LANG__, RATE = __RATE__;
  var HIGHLIGHT = __HL__, LIVE = __LIVE__, AUTO = __AUTO__;
  var synth = window.speechSynthesis, msg = document.getElementById('msg');
  var words = Array.prototype.slice.call(document.querySelectorAll('#text .w'));
  var live = document.getElementById('live'), current = null;
  function clearCurrent() { if (current) { current.classList.remove('cur'); current = null; } }
  function sentenceAt(i) {
    for (var k = 0; k < SENT.length; k++) {
      if (i >= SENT[k][0] && i < SENT[k][1]) { return TEXT.slice(SENT[k][0], SENT[k][1]).trim(); }
    }
    return '';
  }
  function play() {
    if (!synth) { msg.textContent = 'Reading aloud is not supported in this browser.'; return; }
    synth.cancel();
    var u = new SpeechSynthesisUtterance(TEXT);
    u.lang = LANG; u.rate = RATE;
    u.onboundary = function (e) {
      if (e.name !== 'word') { return; }
      if (HIGHLIGHT) {
        clearCurrent();
        for (var j = 0; j < words.length; j++) {
          var s = +words[j].getAttribute('data-s'), en = +words[j].getAttribute('data-e');
          if (e.charIndex >= s && e.charIndex < en) { current = words[j]; current.classList.add('cur'); break; }
        }
      }
      if (LIVE && live) { live.textContent = sentenceAt(e.charIndex); }
    };
    u.onend = function () { clearCurrent(); msg.textContent = 'Finished.'; };
    synth.speak(u);
    msg.textContent = 'Reading aloud.';
  }
  document.getElementById('play').onclick = play;
  document.getElementById('stop').onclick = function () {
    if (synth) { synth.cancel(); }
    clearCurrent(); msg.textContent = 'Stopped.';
  };
  if (AUTO) { play(); }
})();
</script>
"""

BUTTON_CSS = ("background:#000;color:#fff;border:3px solid #FFD400;border-radius:10px;font-size:18px;"
              "font-weight:700;padding:10px 18px;min-height:48px;cursor:pointer;font-family:sans-serif")


def _js(value):
    return json.dumps(value).replace("</", "<\\/")


def speech_highlight(text, lang_tag, rate, highlight, live, autoplay):
    """Read the text with the browser voice, optionally highlighting each word and showing the current sentence."""
    parts, pos = [], 0
    for token in re.split(r"(\s+)", text):
        if token and not token.isspace():
            parts.append(f'<span class="w" data-s="{pos}" data-e="{pos + len(token)}">{html.escape(token)}</span>')
        else:
            parts.append(html.escape(token))
        pos += len(token)
    sentences = [[m.start(), m.end()] for m in re.finditer(r"[^.!?]+[.!?]*\s*", text)]
    live_panel = (f'<div id="live" style="border:2px solid #FFD400;border-radius:10px;padding:10px;'
                  f'margin-bottom:12px;font-size:17px;min-height:2.6em">Ready</div>') if live else ""
    markup = f"""
<div style="font-family:sans-serif;color:#fff">
  <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px">
    <button id="play" style="{BUTTON_CSS}">&#9654; Read aloud</button>
    <button id="stop" style="{BUTTON_CSS}">&#9632; Stop</button>
  </div>
  <p id="msg" role="status" aria-live="polite" style="font-size:14px;margin:0 0 10px"></p>
  {live_panel}
  <div id="text" style="font-size:19px;line-height:1.8">{"".join(parts)}</div>
  <style>
    button:hover {{ background:#FFD400; color:#000; }}
    button:focus-visible {{ outline:4px solid #fff; outline-offset:3px; }}
    .cur {{ background:#FFD400; color:#000; border-radius:3px; }}
  </style>
</div>
"""
    markup += SPEECH_JS.replace("__TEXT__", _js(text)).replace("__SENT__", _js(sentences))\
        .replace("__LANG__", _js(lang_tag)).replace("__RATE__", _js(rate))\
        .replace("__HL__", _js(bool(highlight))).replace("__LIVE__", _js(bool(live)))\
        .replace("__AUTO__", _js(bool(autoplay)))
    height = min(760, 170 + (len(text) // 60 + 2) * 34 + (110 if live else 0))
    _iframe(markup, height=height)
