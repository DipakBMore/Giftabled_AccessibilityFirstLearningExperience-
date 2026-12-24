"""Hands-free voice commands: the browser listens continuously, no recording step.

Runs in the browser's own speech recognition (Chrome or Edge). The listening starts with a
button press, which the browser needs before it allows the microphone.
"""
import json

from frontend.ui import _iframe
from services.voice_commands import COMMANDS

HANDSFREE_HTML = r"""
<style>
  body { margin: 0; background: #000; color: #fff; font-family: sans-serif; font-size: 16px; }
  button { background: #000; color: #fff; border: 3px solid #FFD400; border-radius: 8px;
           padding: 8px 14px; font-weight: 700; cursor: pointer; font-size: 16px; }
  button:focus { outline: 4px solid #FFD400; outline-offset: 2px; }
  #status { margin-left: 12px; }
</style>
<button id="lal-hf" type="button">Start hands-free listening</button>
<span id="status" role="status" aria-live="polite">Off</span>
<script>
(function () {
  var COMMANDS = __COMMANDS__, CONFIRM = __CONFIRM__;
  var P = window.parent, doc = P.document;
  var Recog = window.SpeechRecognition || window.webkitSpeechRecognition;
  var btn = document.getElementById('lal-hf'), status = document.getElementById('status');
  if (!Recog) { btn.disabled = true; status.textContent = 'Needs Chrome or Edge.'; return; }
  var rec = null, listening = false, asked = null;

  function set(text) { status.textContent = text; }
  function say(text) {
    if (!P.speechSynthesis) { return; }
    P.speechSynthesis.cancel();
    var u = new P.SpeechSynthesisUtterance(text);
    u.lang = 'en-IN';
    P.speechSynthesis.speak(u);
  }
  function goTo(entry) {
    var links = doc.querySelectorAll('[data-testid=stSidebarNavLink]');
    for (var i = 0; i < links.length; i++) {
      if (links[i].textContent.indexOf(entry[1]) !== -1) { links[i].click(); return; }
    }
  }
  function match(text) {
    for (var i = 0; i < COMMANDS.length; i++) {
      for (var j = 0; j < COMMANDS[i][2].length; j++) {
        if (text.indexOf(COMMANDS[i][2][j]) !== -1) { return COMMANDS[i]; }
      }
    }
    return null;
  }
  function handle(text) {
    text = (text || '').toLowerCase().trim();
    if (!text) { return; }
    if (asked) {
      if (/\b(yes|yeah|yep|sure|ok)\b/.test(text)) {
        var yes = asked; asked = null; set('Going to ' + yes[1]); goTo(yes);
      } else if (/\b(no|cancel)\b/.test(text)) {
        asked = null; set('Cancelled. Say a page name.');
      } else {
        set('Say yes or no.');
      }
      return;
    }
    var m = match(text);
    if (!m) { set('Heard "' + text + '", which is not a command.'); return; }
    if (!CONFIRM) { set('Going to ' + m[1]); goTo(m); return; }
    asked = m;
    set('Say yes to go to ' + m[1] + ', or no.');
    say('Go to ' + m[1] + '? Say yes or no.');
  }
  function stopListening(message) {
    listening = false;
    btn.textContent = 'Start hands-free listening';
    set(message);
  }
  function start() {
    rec = new Recog();
    rec.continuous = true;
    rec.interimResults = false;
    rec.lang = 'en-IN';
    rec.onresult = function (e) {
      var last = e.results[e.results.length - 1];
      if (last.isFinal) { handle(last[0].transcript); }
    };
    rec.onerror = function (e) {
      if (e.error === 'no-speech' || e.error === 'aborted') { return; }
      stopListening(e.error === 'not-allowed' || e.error === 'service-not-allowed'
        ? 'Microphone blocked. Allow the microphone for this site, then try again.'
        : 'Listening stopped (' + e.error + ').');
      rec = null;
    };
    rec.onend = function () { if (listening && rec) { try { rec.start(); } catch (err) { } } };
    try { rec.start(); } catch (err) { stopListening('Could not start listening.'); return; }
    listening = true;
    btn.textContent = 'Stop hands-free listening';
    set('Listening. Say a page name.');
  }
  btn.addEventListener('click', function () {
    if (listening) { listening = false; if (rec) { rec.stop(); } rec = null; stopListening('Off'); }
    else { start(); }
  });
})();
</script>
"""


def hands_free_box(confirm):
    """Visible box with a start and stop button. The markup depends only on the settings,
    so the browser keeps the listener alive across normal page changes."""
    commands = [[key, label, words] for key, label, words in COMMANDS]
    markup = (HANDSFREE_HTML.replace("__COMMANDS__", json.dumps(commands))
              .replace("__CONFIRM__", "true" if confirm else "false"))
    _iframe(markup, height=70)
