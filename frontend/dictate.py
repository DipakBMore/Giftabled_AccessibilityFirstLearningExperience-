"""Dictate: speak, and the words are typed into the question box as they are recognised.

Uses the browser's own speech recognition (Chrome or Edge). Nothing is recorded or sent to the
server. The text is put into the box, which is then sent with the Send button or Enter.
"""
import json

from frontend.ui import _iframe

DICTATE_HTML = r"""
<style>
  body { margin: 0; background: #000; color: #fff; font-family: sans-serif; font-size: 16px; }
  button { background: #000; color: #fff; border: 3px solid #FFD400; border-radius: 8px;
           padding: 8px 14px; font-weight: 700; cursor: pointer; font-size: 16px; min-height: 44px; }
  button:focus { outline: 4px solid #0055ff; outline-offset: 2px; }
  button[aria-pressed=true] { background: #FFD400; color: #000; }
  #status { margin-left: 12px; }
</style>
<button id="lal-dictate" type="button" aria-pressed="false">Dictate</button>
<span id="status" role="status" aria-live="polite">Off</span>
<script>
(function () {
  var TARGET = __TARGET__;
  var P = window.parent, doc = P.document;
  var Recog = window.SpeechRecognition || window.webkitSpeechRecognition;
  var btn = document.getElementById('lal-dictate'), status = document.getElementById('status');
  if (!Recog) { btn.disabled = true; status.textContent = 'Dictation needs Chrome or Edge.'; return; }
  var rec = null, active = false;

  function field() {
    return doc.querySelector('input[aria-label="' + TARGET + '"]')
      || doc.querySelector('textarea[aria-label="' + TARGET + '"]');
  }

  // Streamlit keeps its own copy of the box text, so the change is sent as a real input event.
  function append(text) {
    var el = field();
    if (!el) { status.textContent = 'Could not find the question box.'; return false; }
    var proto = el.tagName === 'TEXTAREA' ? P.HTMLTextAreaElement.prototype : P.HTMLInputElement.prototype;
    var setter = Object.getOwnPropertyDescriptor(proto, 'value').set;
    var joined = (el.value ? el.value.replace(/\s+$/, '') + ' ' : '') + text.trim();
    setter.call(el, joined);
    el.dispatchEvent(new P.Event('input', { bubbles: true }));
    return true;
  }

  function start() {
    rec = new Recog();
    rec.lang = 'en-IN';
    rec.continuous = true;
    rec.interimResults = false;
    rec.onresult = function (event) {
      for (var i = event.resultIndex; i < event.results.length; i++) {
        if (event.results[i].isFinal) { append(event.results[i][0].transcript); }
      }
      status.textContent = 'Listening. Words are typed into the box.';
    };
    rec.onerror = function (event) {
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        active = false; status.textContent = 'Microphone access is blocked.';
      } else if (event.error !== 'no-speech') {
        status.textContent = 'Could not hear you. Try again.';
      }
    };
    rec.onend = function () {
      // Recognition can stop by itself after a pause, so it is restarted while dictation is on.
      if (active) { try { rec.start(); } catch (e) { stop(); } } else { status.textContent = 'Off'; }
    };
    try { rec.start(); } catch (e) { active = false; status.textContent = 'Could not start.'; return; }
    active = true;
    btn.textContent = 'Stop dictating';
    btn.setAttribute('aria-pressed', 'true');
    status.textContent = 'Listening. Words are typed into the box.';
  }

  function stop() {
    active = false;
    if (rec) { try { rec.stop(); } catch (e) { } }
    btn.textContent = 'Dictate';
    btn.setAttribute('aria-pressed', 'false');
    status.textContent = 'Off';
  }

  btn.addEventListener('click', function () { if (active) { stop(); } else { start(); } });
})();
</script>
"""


def dictate_box(target_label):
    """Dictate button. Its words go into the text box whose label is target_label."""
    markup = DICTATE_HTML.replace("__TARGET__", json.dumps(target_label))
    _iframe(markup, height=60)
