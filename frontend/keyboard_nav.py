"""Keyboard navigation for accessibility.

Arrow keys move focus. Space key: 1 tap activates, 2 taps goes back, 3 taps goes to Home.
Installed once in the parent page so it survives Streamlit reruns.
"""

KEYBOARD_NAV_JS = r"""
(function () {
  if (window.__lalKeys) { return; }
  window.__lalKeys = true;
  var spaceCount = 0, spaceTimer = null;
  var TAP_DELAY = 450;

  function settings() {
    var el = document.getElementById('lal-flags');
    if (el && el.getAttribute('data-flags')) {
      try { return JSON.parse(el.getAttribute('data-flags')); } catch (err) { }
    }
    return {kb_nav: false};
  }

  function isTyping(target) {
    if (!target || !target.closest) { return false; }
    var tag = (target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select') { return true; }
    if (target.isContentEditable) { return true; }
    var role = (target.getAttribute && target.getAttribute('role')) || '';
    return role === 'textbox' || role === 'combobox' || role === 'searchbox';
  }

  function visible(el) {
    if (!el || !el.getBoundingClientRect) { return false; }
    var r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) { return false; }
    var style = window.getComputedStyle(el);
    return style.visibility !== 'hidden' && style.display !== 'none';
  }

  function focusables() {
    var nodes = Array.prototype.slice.call(document.querySelectorAll(
      'button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"]), [role="button"], [role="link"], [role="radio"], [role="checkbox"], [role="tab"], [role="menuitem"]'
    ));
    return nodes.filter(function (el) { return visible(el); });
  }

  function moveFocus(step) {
    var items = focusables();
    if (!items.length) { return; }
    var active = document.activeElement;
    var idx = items.indexOf(active);
    if (idx === -1) {
      idx = step > 0 ? 0 : items.length - 1;
    } else {
      idx = (idx + step + items.length) % items.length;
    }
    items[idx].focus({preventScroll: false});
  }

  function clickFocused() {
    var el = document.activeElement;
    if (!el || el === document.body || el === document.documentElement) { return; }
    el.click();
  }

  function goBack() {
    window.history.back();
  }

  function goHome() {
    var links = document.querySelectorAll('[data-testid=stSidebarNavLink]');
    for (var i = 0; i < links.length; i++) {
      if ((links[i].textContent || '').trim().toLowerCase().indexOf('home') !== -1) {
        links[i].click();
        return;
      }
    }
    window.location.hash = '';
  }

  function handleSpace(e) {
    if (isTyping(e.target)) { return; }
    e.preventDefault();
    spaceCount += 1;
    clearTimeout(spaceTimer);
    spaceTimer = setTimeout(function () {
      var count = spaceCount;
      spaceCount = 0;
      if (count === 1) { clickFocused(); }
      else if (count === 2) { goBack(); }
      else { goHome(); }
    }, TAP_DELAY);
  }

  document.addEventListener('keydown', function (e) {
    var s = settings();
    if (!s.kb_nav) { return; }
    if (e.altKey || e.ctrlKey || e.metaKey) { return; }
    var key = e.key;
    if (key === 'ArrowDown' || key === 'ArrowRight') {
      if (isTyping(e.target)) { return; }
      e.preventDefault();
      moveFocus(1);
      return;
    }
    if (key === 'ArrowUp' || key === 'ArrowLeft') {
      if (isTyping(e.target)) { return; }
      e.preventDefault();
      moveFocus(-1);
      return;
    }
    if (key === ' ' || key === 'Spacebar') {
      handleSpace(e);
    }
  }, true);
})();
"""
