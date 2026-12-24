"""Hover reading: speaks the name of a menu, button, link, field or heading under the mouse.

The script is injected into the page itself (not into the helper frame), so it keeps working
when Streamlit replaces the frame on a later run. It reads the current settings from the hidden
element that every page run rewrites: the Screen reader boxes "Read hovered or focused controls
aloud" and "Describe images and icons".
"""

VOICE_HOVER_JS = r"""
(function () {
  if (window.__lalVoice) { return; }
  window.__lalVoice = true;
  var CONTROL = 'button,a,input,select,textarea,[role=radio],[role=checkbox],[role=option],[role=slider],[role=tab],[role=menuitem]';
  var HEADING = 'h1,h2,h3,h4,h5,h6';
  var timer = null, unlocked = false, lastText = '', lastTime = 0;

  function settings() {
    var el = document.getElementById('lal-flags');
    if (el && el.getAttribute('data-flags')) {
      try { return JSON.parse(el.getAttribute('data-flags')); } catch (err) { }
    }
    return {hover: false, describe: false};
  }
  // Browsers block spoken output until the user has clicked or pressed a key once.
  function unlock() {
    if (unlocked || !window.speechSynthesis) { return; }
    unlocked = true;
    var u = new SpeechSynthesisUtterance(' ');
    u.volume = 0;
    window.speechSynthesis.speak(u);
  }
  function say(text) {
    if (!text || !window.speechSynthesis) { return; }
    var now = Date.now();
    // Hover and keyboard focus can both report the same control; speak it once.
    if (text === lastText && now - lastTime < 1500) { return; }
    lastText = text;
    lastTime = now;
    window.speechSynthesis.cancel();
    var u = new SpeechSynthesisUtterance(text);
    u.lang = 'en-IN';
    window.speechSynthesis.speak(u);
  }
  function labelOf(el) {
    var label = el.getAttribute('aria-label') || el.getAttribute('title') || '';
    if (!label && el.labels && el.labels.length) { label = el.labels[0].innerText; }
    return (label || el.innerText || el.value || '').trim();
  }
  function read(el) {
    if (!el || !el.closest) { return; }
    var s = settings();
    var control = el.closest(CONTROL + ',' + HEADING);
    if (control && s.hover) { say(labelOf(control)); return; }
    var image = el.closest('img,svg');
    if (image && s.describe) {
      var text = image.getAttribute('alt') || image.getAttribute('aria-label') || image.getAttribute('title');
      if (!text) { text = image.tagName.toLowerCase() === 'img' ? 'Image with no description' : 'Icon'; }
      say(text);
    }
  }
  document.addEventListener('mouseover', function (e) {
    clearTimeout(timer);
    var target = e.target;
    timer = setTimeout(function () { read(target); }, 350);
  }, true);
  document.addEventListener('focusin', function (e) { read(e.target); }, true);
  document.addEventListener('pointerdown', unlock, true);
  document.addEventListener('keydown', unlock, true);
})();
"""
