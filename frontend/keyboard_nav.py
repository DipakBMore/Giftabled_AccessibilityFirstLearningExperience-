"""Keyboard navigation for accessibility.

Up and Down arrows move focus. Left and Right arrows switch between the menu and the display. Space key: 1 tap activates, 2 taps goes back, 3 taps goes to Home.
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

  // Left and Right: switch between the menu (sidebar) and the display only.
  function panelOf(el) {
    var side = document.querySelector('[data-testid=stSidebar]');
    var main = document.querySelector('[data-testid=stMain]');
    if (side && el && side.contains(el)) { return 'menu'; }
    if (main && el && main.contains(el)) { return 'display'; }
    return null;
  }

  function focusMenu() {
    var side = document.querySelector('[data-testid=stSidebar]');
    if (!side) { return; }
    var target = side.querySelector('[data-testid=stSidebarNavLink][aria-current=page]')
      || side.querySelector('[data-testid=stSidebarNavLink]')
      || side.querySelector('button');
    if (target) { target.focus(); }
  }

  function focusDisplay() {
    var main = document.querySelector('[data-testid=stMain]');
    if (!main) { return; }
    var target = main.querySelector('h1, h2') || main;
    if (!target.hasAttribute('tabindex')) { target.setAttribute('tabindex', '-1'); }
    target.focus();
  }

  function switchPanel(step) {
    var panel = panelOf(document.activeElement);
    if (step > 0 && panel === 'menu') { focusDisplay(); return true; }
    if (step < 0 && panel === 'display') { focusMenu(); return true; }
    return false;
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
    if (key === 'ArrowDown' || key === 'ArrowUp') {
      if (isTyping(e.target)) { return; }
      e.preventDefault();
      moveFocus(key === 'ArrowDown' ? 1 : -1);
      return;
    }
    // Left and Right only move between the menu (sidebar) and the display.
    if (key === 'ArrowRight' || key === 'ArrowLeft') {
      if (isTyping(e.target)) { return; }
      if (switchPanel(key === 'ArrowRight' ? 1 : -1)) { e.preventDefault(); }
      return;
    }
    if (key === ' ' || key === 'Spacebar') {
      handleSpace(e);
    }
  }, true);
})();
"""
