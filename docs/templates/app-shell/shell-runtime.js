/* Canonical Shared Runtime (window.RhopeShell) for all Rhope-Ops HTML WebUI apps.
 * Network: localhost loopback only (http://127.0.0.1:<port>/api/* via same-origin fetch when hosted by WebBridge).
 * Writes: localStorage UI preferences (theme, buttonStyle) and list views (sort, columns, page, fixed-option filters; never search text or row data). The signed-in user is kept in memory only.
 * Downloads: a CSV file built in the page and saved to the device (nothing is sent).
 * Credentials: reads ephemeral session X-Anax-Token provided by local WebBridge.
 */
(function (global) {
  'use strict';

  var PREF_KEY = 'rhope_ui_prefs_v1';
  var cfg = { appName: 'App', slug: 'app', version: '', tutorialSteps: [], hooks: {} };
  var state = {
    theme: 'system', buttonStyle: 'default', activeView: 'home', tutorialIdx: 0,
    tutorialDone: false, modalStack: [], modalClose: {}, lastOpener: null, bridgeToken: '',
    bridgeAvailable: false, initialized: false, lastConfig: null,
    toastTimer: 0, popTimer: 0, pingTimer: 0, signedInUser: null, whoamiPromise: null
  };

  // Shorthand element lookup by DOM id.
  function el(id) { return document.getElementById(id); }

  // Escape HTML special characters before markup insertion.
  function esc(val) {
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  // Load app metadata and tutorial steps from inline JSON script tag.
  function loadManifest() {
    var tag = el('rhopeManifestData');
    if (!tag) return;
    try {
      var parsed = JSON.parse(tag.textContent || '{}');
      cfg.appName = parsed.appName || cfg.appName;
      cfg.slug = parsed.slug || cfg.slug;
      cfg.tutorialSteps = Array.isArray(parsed.tutorialSteps) ? parsed.tutorialSteps : [];
    } catch (_) { /* ignore malformed inline JSON fallback */ }
  }

  // Read the app version from the inline manifest (the diagnostics text uses it).
  function readManifestVersion() {
    var tag = el('rhopeManifestData');
    try { cfg.version = JSON.parse(tag ? tag.textContent : '{}').version || ''; } catch (_) { cfg.version = ''; }
  }

  // Return localStorage completion key scoped by app slug.
  function tutKey() { return 'rhope_tut_done_' + cfg.slug + '_v1'; }

  /**
   * Restore saved theme, button style, and tutorial completion from localStorage.
   * @returns {void}
   */
  function readPrefs() {
    try {
      var raw = localStorage.getItem(PREF_KEY);
      if (raw) {
        var obj = JSON.parse(raw);
        if (obj && (obj.theme === 'light' || obj.theme === 'dark' || obj.theme === 'system')) state.theme = obj.theme;
        if (obj && (obj.buttonStyle === 'default' || obj.buttonStyle === 'icons')) state.buttonStyle = obj.buttonStyle;
      }
      state.tutorialDone = localStorage.getItem(tutKey()) === '1';
    } catch (_) { /* storage blocked fallback */ }
  }

  // Persist user theme and button style preferences locally and to WebBridge.
  function writePrefs() {
    try {
      localStorage.setItem(PREF_KEY, JSON.stringify({ theme: state.theme, buttonStyle: state.buttonStyle }));
    } catch (_) { /* ignore storage failure */ }
    if (state.bridgeAvailable) apiPost('/api/prefs', { theme: state.theme, buttonStyle: state.buttonStyle }).catch(function () {});
  }

  /**
   * Apply selected color theme ('light', 'dark', or 'system') and sync button pressed state.
   * @param {string} next - Theme choice name.
   * @returns {void}
   */
  function applyTheme(next) {
    state.theme = (next === 'light' || next === 'dark') ? next : 'system';
    var root = document.documentElement;
    if (state.theme === 'system') root.removeAttribute('data-theme');
    else root.setAttribute('data-theme', state.theme);
    var segMap = { system: el('btnThemeSystem'), light: el('btnThemeLight'), dark: el('btnThemeDark') };
    Object.keys(segMap).forEach(function (k) {
      if (segMap[k]) segMap[k].setAttribute('aria-pressed', String(state.theme === k));
    });
    var railBtn = el('btnRailTheme');
    if (railBtn) {
      var effectiveDark = state.theme === 'dark' || (state.theme === 'system' && global.matchMedia && global.matchMedia('(prefers-color-scheme: dark)').matches);
      railBtn.setAttribute('aria-label', effectiveDark ? 'Switch to light theme' : 'Switch to dark theme');
    }
  }

  // Switch global button presentation between 'default' and 'icons'.
  function applyButtonStyle(next) {
    state.buttonStyle = (next === 'icons') ? 'icons' : 'default';
    document.documentElement.setAttribute('data-button-style', state.buttonStyle);
    var dBtn = el('btnStyleDefault');
    var iBtn = el('btnStyleIcons');
    if (dBtn) dBtn.setAttribute('aria-pressed', String(state.buttonStyle === 'default'));
    if (iBtn) iBtn.setAttribute('aria-pressed', String(state.buttonStyle === 'icons'));
  }

  // Display transient accessible notification banner.
  function toast(msg) {
    var box = el('toastEl');
    if (!box) return;
    clearTimeout(state.toastTimer);
    box.textContent = String(msg || '');
    box.hidden = false;
    state.toastTimer = setTimeout(function () { box.hidden = true; }, 4000);
  }

  /**
   * Show or hide a wrapping inline alert box inside a section or modal.
   * @param {string} id - Target alert DOM element id.
   * @param {string} msg - Alert text (empty hides box).
   * @param {string} kind - Modifier ('error', 'warn', or 'ok').
   * @returns {void}
   */
  function setInlineAlert(id, msg, kind) {
    var box = el(id);
    if (!box) return;
    if (!msg) {
      box.hidden = true;
      box.textContent = '';
      return;
    }
    box.className = 'inline-alert inline-alert--' + (kind || 'error');
    box.textContent = String(msg);
    box.hidden = false;
  }

  /**
   * Anchor and show explanatory popover next to an aria-disabled control.
   * @param {Element} target - Clicked aria-disabled element.
   * @param {string} reason - User-facing explanation text.
   * @returns {void}
   */
  function showDisabledPopover(target, reason) {
    var pop = el('disabledPopover');
    if (!pop) return;
    clearTimeout(state.popTimer);
    pop.textContent = reason || 'This action is locked. Complete setup first.';
    pop.hidden = false;
    var rect = target.getBoundingClientRect();
    var left = Math.max(12, Math.min(rect.left, global.innerWidth - 332));
    var top = (rect.bottom + 8 + pop.offsetHeight < global.innerHeight) ? rect.bottom + 8 : Math.max(12, rect.top - pop.offsetHeight - 8);
    pop.style.left = Math.round(left) + 'px';
    pop.style.top = Math.round(top) + 'px';
    state.popTimer = setTimeout(hideDisabledPopover, 5000);
  }

  // Dismiss the disabled-control explanation popover.
  function hideDisabledPopover() {
    var pop = el('disabledPopover');
    if (pop) pop.hidden = true;
    clearTimeout(state.popTimer);
  }

  /**
   * Activate a primary workspace view and synchronize navigation rail state.
   * @param {string} viewId - Target view slug (e.g. 'home', 'settings').
   * @returns {void}
   */
  function switchView(viewId) {
    state.activeView = viewId;
    var views = document.querySelectorAll('.view-section');
    for (var i = 0; i < views.length; i++) {
      var v = views[i];
      var match = (v.id === 'view' + viewId.charAt(0).toUpperCase() + viewId.slice(1)) || (v.getAttribute('data-view') === viewId);
      v.hidden = !match;
    }
    var navBtns = document.querySelectorAll('.rail-nav-btn');
    for (var j = 0; j < navBtns.length; j++) {
      var nb = navBtns[j];
      var isCur = nb.getAttribute('data-view') === viewId;
      nb.classList.toggle('is-active', isCur);
      if (isCur) nb.setAttribute('aria-current', 'page');
      else nb.removeAttribute('aria-current');
    }
    var setBtn = el('btnRailSettings');
    if (setBtn) {
      var inSet = viewId === 'settings';
      setBtn.classList.toggle('is-active', inSet);
      setBtn.setAttribute('aria-pressed', String(inSet));
    }
    if (typeof cfg.hooks.onViewChange === 'function') cfg.hooks.onViewChange(viewId);
  }

  // Return ordered focusable visible elements inside a modal dialog.
  function getFocusable(container) {
    var list = container.querySelectorAll('a[href],button,input,select,textarea,[tabindex]:not([tabindex="-1"])');
    var visible = [];
    for (var i = 0; i < list.length; i++) {
      var node = list[i];
      if (!node.hidden && !node.disabled && node.offsetParent !== null) visible.push(node);
    }
    return visible;
  }

  // True while the top dialog is the tutorial tour card: the screen behind it stays usable, so no focus or key trap applies.
  function tourCardOpen() {
    var top = state.modalStack.length ? el(state.modalStack[state.modalStack.length - 1]) : null;
    return !!(top && !top.hidden && top.id === 'tutorialModal' && top.classList.contains('tut-tour'));
  }

  // Open a modal dialog onto the focus stack and focus its first interactive control.
  function openModal(modalId, opener) {
    var modal = el(modalId);
    if (!modal) return;
    if (state.modalStack.indexOf(modalId) === -1) state.modalStack.push(modalId);
    state.lastOpener = opener || document.activeElement;
    modal.hidden = false;
    var focusables = getFocusable(modal);
    if (focusables.length) focusables[0].focus();
  }

  /**
   * Close top or specified modal and restore keyboard focus to its opener.
   * @param {string} [modalId] - Optional modal element id to close.
   * @returns {void}
   */
  function closeModal(modalId) {
    var id = modalId || state.modalStack[state.modalStack.length - 1];
    if (!id || id === 'sessionEndedVeil') return;
    var modal = el(id);
    if (modal) modal.hidden = true;
    state.modalStack = state.modalStack.filter(function (x) { return x !== id; });
    var onClose = state.modalClose[id];
    if (onClose) { delete state.modalClose[id]; onClose(); }
    if (state.modalStack.length === 0 && state.lastOpener && typeof state.lastOpener.focus === 'function') {
      state.lastOpener.focus();
      state.lastOpener = null;
    } else if (state.modalStack.length > 0) {
      var top = el(state.modalStack[state.modalStack.length - 1]);
      var f = top ? getFocusable(top) : [];
      if (f.length) f[0].focus();
    }
  }

  /**
   * Trap Tab and Shift+Tab keyboard focus inside the active top modal dialog.
   * @param {KeyboardEvent} e - Keydown event object.
   * @returns {void}
   */
  function handleFocusTrap(e) {
    if (!state.modalStack.length || tourCardOpen()) return;
    var modal = el(state.modalStack[state.modalStack.length - 1]);
    if (!modal || modal.hidden) return;
    var focusables = getFocusable(modal);
    if (!focusables.length) return;
    var first = focusables[0];
    var last = focusables[focusables.length - 1];
    if (e.key === 'Tab') {
      if (e.shiftKey && (document.activeElement === first || !modal.contains(document.activeElement))) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (document.activeElement === last || !modal.contains(document.activeElement))) {
        e.preventDefault();
        first.focus();
      }
    }
  }

  /**
   * Render current tutorial walkthrough step, show 128px logo on step 0, and switch underlying view.
   * Step 0 and kind "setup" steps show the wide dialog; other steps show the small corner tour card.
   * @returns {void}
   */
  function renderTutorialStep() {
    var steps = cfg.tutorialSteps.length ? cfg.tutorialSteps : [{
      view: 'home',
      heading: 'This is ' + cfg.appName + '. Let\'s get started.',
      body: 'Use the left navigation rail to move across views, check Settings, and validate packages.',
      hint: 'Workspace overview is active.'
    }];
    if (state.tutorialIdx < 0) state.tutorialIdx = 0;
    if (state.tutorialIdx >= steps.length) state.tutorialIdx = steps.length - 1;
    var step = steps[state.tutorialIdx];
    var hero = el('tutHeroWrap');
    if (hero) hero.hidden = (state.tutorialIdx !== 0);
    // Step 1 (welcome) uses the normal dialog; steps with kind "setup" (import, OPRs, first settings) the wide one.
    // Every other step only shows a screen: a small card in the lower right corner, no dark backdrop.
    var tm = el('tutorialModal');
    if (tm) {
      tm.classList.toggle('tut-tour', state.tutorialIdx !== 0 && step.kind !== 'setup');
      tm.setAttribute('aria-modal', tm.classList.contains('tut-tour') ? 'false' : 'true');   // a tour card does not hide the screen
    }
    if (el('tutorialBox')) el('tutorialBox').classList.toggle('modal-wide', step.kind === 'setup');
    if (el('tutStepHeading')) el('tutStepHeading').textContent = step.heading || ('Step ' + (state.tutorialIdx + 1));
    if (el('tutStepBody')) el('tutStepBody').textContent = step.body || '';
    if (el('tutViewHint')) el('tutViewHint').textContent = step.hint || ('Viewing: ' + (step.view || 'home'));
    if (el('tutStepCount')) el('tutStepCount').textContent = 'Step ' + (state.tutorialIdx + 1) + ' of ' + steps.length;
    var backBtn = el('btnTutBack');
    if (backBtn) backBtn.setAttribute('aria-disabled', state.tutorialIdx === 0 ? 'true' : 'false');
    if (backBtn && state.tutorialIdx === 0) backBtn.setAttribute('data-disabled-reason', 'You are on Step 1. Click Next to continue the walkthrough.');
    var lbl = el('btnTutNextLbl');
    if (lbl) lbl.textContent = (state.tutorialIdx === steps.length - 1) ? 'Finish' : 'Next';
    if (step.view) switchView(step.view);
  }

  // Mark tutorial completed in localStorage and close walkthrough modal.
  function finishTutorial(opener) {
    state.tutorialDone = true;
    try { localStorage.setItem(tutKey(), '1'); } catch (_) {}
    closeModal('tutorialModal');
    if (typeof cfg.hooks.onTutorialComplete === 'function') cfg.hooks.onTutorialComplete(opener);
  }

  // Open walkthrough modal starting at step 0.
  function openTutorial(isReplay, opener) {
    state.tutorialIdx = 0;
    renderTutorialStep();
    openModal('tutorialModal', opener);
  }

  // Read WebBridge auth token from global var, cookie, or query string.
  function readToken() {
    if (global.__RHOPE_TOKEN__) return String(global.__RHOPE_TOKEN__);
    var m = document.cookie.match(/(?:^|;\s*)anax_token=([^;]+)/);
    if (m) return decodeURIComponent(m[1]);
    var q = new URLSearchParams(global.location.search || '');
    return q.get('t') || '';
  }

  // Build fetch headers with JSON content type and ephemeral X-Anax-Token.
  function apiHeaders(extra) {
    var h = { 'Content-Type': 'application/json' };
    if (state.bridgeToken) h['X-Anax-Token'] = state.bridgeToken;
    if (extra) Object.keys(extra).forEach(function (k) { h[k] = extra[k]; });
    return h;
  }

  // Send same-origin GET JSON request to WebBridge API endpoint.
  function apiGet(path) {
    return fetch(path, { method: 'GET', headers: apiHeaders(), credentials: 'same-origin' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }

  /**
   * Send same-origin POST JSON payload to a WebBridge API endpoint.
   * @param {string} path - Relative API endpoint path starting with '/api/'.
   * @param {object} payload - Serializable JSON request body.
   * @returns {Promise} Resolves with parsed JSON response object.
   */
  function apiPost(path, payload) {
    return fetch(path, {
      method: 'POST', headers: apiHeaders(), credentials: 'same-origin', body: JSON.stringify(payload || {})
    }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json().catch(function () { return {}; });
    });
  }

  // Show welcome text in the header status element (textContent only, never markup).
  // hover: optional 2-line tooltip (name line, then branch and office line); empty clears it.
  function showWelcome(text, hover) {
    var w = el('shellWelcome');
    if (!w) return;
    w.textContent = text;
    if (hover) w.title = hover; else w.removeAttribute('title');
  }

  /**
   * Put the wing prefix that the bridge found in the signed-in person's own display name into the
   * empty Wing prefix setting, as a suggestion. It is saved only when the person selects Save.
   * @returns {void}
   */
  function suggestWingPrefix() {
    var f = el('cfgWingPrefix');
    var u = state.signedInUser;
    var saved = state.lastConfig && state.lastConfig.wingPrefix;
    // Wait for the saved settings: a saved prefix always wins over a suggestion (the two requests run at the same time).
    if (!f || !state.lastConfig || saved || f.value || !u || !u.wingPrefixSuggestion) return;
    var sug = String(u.wingPrefixSuggestion).toUpperCase();
    if (!/^[A-Z0-9]{3,10}$/.test(sug)) return;
    f.value = sug;
    f.title = 'Suggested from your account name. Select Save to keep it.';
  }

  /**
   * Ask the local WebBridge who is signed in (GET /api/whoami), once per page.
   * Fills the header welcome element and keeps the user in memory only (RhopeShell.signedInUser).
   * Any error or HTTP 404 (older engine) shows "Not signed in". The identity goes nowhere else.
   * @returns {Promise} Resolves with the user object, or null when not signed in.
   */
  function whoami() {
    if (state.whoamiPromise) return state.whoamiPromise;
    state.whoamiPromise = apiGet('/api/whoami').then(function (w) {
      if (w && w.signedIn === true) {
        state.signedInUser = w;
        var hover = [w.detail1, w.detail2].filter(function (x) { return x; }).join('\n');
        showWelcome(w.welcome ? String(w.welcome) : 'Welcome, ' + (w.Title ? String(w.Title) : 'user'), hover);
        suggestWingPrefix();
        return w;
      }
      state.signedInUser = null;
      showWelcome('Not signed in');
      return null;
    }).catch(function () {
      state.signedInUser = null;
      state.whoamiPromise = null;  // a failed read (bridge not ready yet) may be tried again
      showWelcome('Not signed in');
      return null;
    });
    return state.whoamiPromise;
  }

  /**
   * Probe local WebBridge /api/health, load shared config/update state, and schedule heartbeat pings.
   * @returns {void}
   */
  function initWebBridge() {
    state.bridgeToken = readToken();
    if (!global.location || !/^https?:$/.test(global.location.protocol)) {
      if (el('standaloneBanner')) el('standaloneBanner').hidden = false;
      if (el('railStatus')) el('railStatus').textContent = 'Standalone preview';
      showWelcome('Not signed in');
      return;
    }
    apiGet('/api/health').then(function (h) {
      state.bridgeAvailable = true;
      whoami();
      if (el('standaloneBanner')) el('standaloneBanner').hidden = true;
      if (el('railStatus')) el('railStatus').textContent = h && h.statusText ? h.statusText : '';  // connected: nothing to say; the rail shows the name
      apiGet('/api/prefs').then(function (p) {
        if (!p) return;
        if (p.theme === 'light' || p.theme === 'dark' || p.theme === 'system') applyTheme(p.theme);
        if (p.buttonStyle === 'default' || p.buttonStyle === 'icons') applyButtonStyle(p.buttonStyle);
      }).catch(function () {});
      apiGet('/api/config').then(function (c) {
        state.lastConfig = c || {};
        if (c && c.wingPrefix && el('cfgWingPrefix')) {
          el('cfgWingPrefix').value = c.wingPrefix;
          el('cfgWingPrefix').removeAttribute('title');  // a saved value is not a suggestion
        }
        suggestWingPrefix();
        if (c && c.siteUrl && el('cfgSiteUrl')) el('cfgSiteUrl').value = c.siteUrl;
        if (typeof cfg.hooks.onConfig === 'function') cfg.hooks.onConfig(state.lastConfig);
      }).catch(function () {});
      apiGet('/api/update-check').then(function (u) {
        if (u && u.updateAvailable) {
          var ver = u.latestVersion ? String(u.latestVersion).replace(/^v/i, '') : '';
          var tail = '). Select Update to install safely from Teams.';
          if (el('updateBannerText')) el('updateBannerText').textContent = 'Update available (' + (ver ? 'v' + ver : 'newer') + tail;
          if (el('updateBanner')) el('updateBanner').hidden = false;
          if (el('topUpdateChip')) el('topUpdateChip').hidden = false;
        }
      }).catch(function () {});
    }).catch(function () {
      if (el('standaloneBanner')) el('standaloneBanner').hidden = false;
      if (el('railStatus')) el('railStatus').textContent = 'Not connected. Start the app again from its desktop shortcut.';
      showWelcome('Not signed in');
    });
    state.pingTimer = setInterval(function () { if (state.bridgeAvailable) apiPost('/api/ping', {}).catch(function () {}); }, 30000);
    global.addEventListener('pagehide', function () {
      if (state.bridgeAvailable && navigator.sendBeacon) {
        navigator.sendBeacon('/api/ping', new Blob([JSON.stringify({ bye: true, token: state.bridgeToken })], { type: 'application/json' }));
      }
    });
  }

  // Trigger clean WebBridge shutdown and show session-ended veil.
  function endSession() {
    closeModal('endSessionModal');
    if (state.bridgeAvailable) {
      apiPost('/api/shutdown', {}).catch(function () {});
      state.bridgeAvailable = false;
    }
    clearInterval(state.pingTimer);
    openModal('sessionEndedVeil');
  }

  /**
   * Register keyboard shortcuts, aria-disabled popover triggers, and focus trap handlers.
   * @returns {void}
   */
  function bindGlobalKeyAndFocusHandlers() {
    document.addEventListener('click', function (e) {
      var dis = e.target && e.target.closest ? e.target.closest('[aria-disabled="true"]') : null;
      if (dis) {
        e.preventDefault();
        e.stopImmediatePropagation();
        showDisabledPopover(dis, dis.getAttribute('data-disabled-reason'));
        return;
      }
      var pop = el('disabledPopover');
      if (pop && !pop.hidden && !pop.contains(e.target)) hideDisabledPopover();
    }, true);
    document.addEventListener('focusin', function (e) {
      if (!state.modalStack.length || tourCardOpen()) return;
      var modal = el(state.modalStack[state.modalStack.length - 1]);
      if (modal && !modal.hidden && !modal.contains(e.target)) {
        var f = getFocusable(modal);
        if (f.length) f[0].focus();
      }
    });
    document.addEventListener('keydown', function (e) {
      handleFocusTrap(e);
      if (e.key === 'Escape') { hideDisabledPopover(); if (state.modalStack.length) closeModal(); return; }
      if (state.modalStack.length > 0 && !tourCardOpen()) return;
      if (e.key === 'F1') { e.preventDefault(); openModal('helpModal', document.activeElement); return; }
      if (e.key === 'F5') {
        e.preventDefault();
        if (typeof cfg.hooks.onRefresh === 'function') cfg.hooks.onRefresh();
        else toast('Workspace refreshed.');
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key === ',') { e.preventDefault(); switchView('settings'); return; }
      if ((e.ctrlKey || e.metaKey) && (e.key === 'f' || e.key === 'F')) {
        var srch = document.querySelector('[data-search-input]');
        if (srch) { e.preventDefault(); srch.focus(); }
        return;
      }
      if ((e.ctrlKey || e.metaKey) && /^[1-9]$/.test(e.key)) {
        var navs = document.querySelectorAll('.rail-nav-btn');
        var idx = parseInt(e.key, 10) - 1;
        if (navs[idx]) { e.preventDefault(); switchView(navs[idx].getAttribute('data-view')); }
      }
    });
  }

  /**
   * Bind navigation rail, modal action buttons, and tutorial walkthrough controls.
   * @returns {void}
   */
  function bindRailAndModalControls() {
    var navs = document.querySelectorAll('.rail-nav-btn');
    for (var i = 0; i < navs.length; i++) {
      (function (btn) { btn.addEventListener('click', function () { switchView(btn.getAttribute('data-view')); }); })(navs[i]);
    }
    if (el('btnRailSettings')) el('btnRailSettings').addEventListener('click', function () { switchView('settings'); });
    if (el('btnRailHelp')) el('btnRailHelp').addEventListener('click', function (e) { openModal('helpModal', e.currentTarget); });
    if (el('btnRailTheme')) el('btnRailTheme').addEventListener('click', function () {
      var darkNow = document.documentElement.getAttribute('data-theme') === 'dark' || (state.theme === 'system' && global.matchMedia && global.matchMedia('(prefers-color-scheme: dark)').matches);
      applyTheme(darkNow ? 'light' : 'dark');
      writePrefs();
    });
    if (el('btnRailRefresh')) el('btnRailRefresh').addEventListener('click', function () {
      if (typeof cfg.hooks.onRefresh === 'function') cfg.hooks.onRefresh();
      else toast('Workspace refreshed.');
    });
    if (el('btnBandClose')) el('btnBandClose').addEventListener('click', function (e) { openModal('endSessionModal', e.currentTarget); });
    if (el('btnEndCancel')) el('btnEndCancel').addEventListener('click', function () { closeModal('endSessionModal'); });
    if (el('btnEndCancelIcon')) el('btnEndCancelIcon').addEventListener('click', function () { closeModal('endSessionModal'); });
    if (el('btnEndConfirm')) el('btnEndConfirm').addEventListener('click', endSession);
    if (el('btnHelpDone')) el('btnHelpDone').addEventListener('click', function () { closeModal('helpModal'); });
    if (el('btnHelpCloseIcon')) el('btnHelpCloseIcon').addEventListener('click', function () { closeModal('helpModal'); });
    if (el('btnReplayTutorialSettings')) el('btnReplayTutorialSettings').addEventListener('click', function (e) { openTutorial(true, e.currentTarget); });
    if (el('btnReplayTutorialHelp')) el('btnReplayTutorialHelp').addEventListener('click', function (e) { closeModal('helpModal'); openTutorial(true, e.currentTarget); });
    if (el('btnTutBack')) el('btnTutBack').addEventListener('click', function () { state.tutorialIdx--; renderTutorialStep(); });
    if (el('btnTutSkip')) el('btnTutSkip').addEventListener('click', function () { finishTutorial(); });
    if (el('btnTutCloseIcon')) el('btnTutCloseIcon').addEventListener('click', function () { finishTutorial(); });
    if (el('btnTutNext')) el('btnTutNext').addEventListener('click', function () {
      var maxIdx = Math.max(0, (cfg.tutorialSteps.length || 1) - 1);
      if (state.tutorialIdx >= maxIdx) finishTutorial();
      else { state.tutorialIdx++; renderTutorialStep(); }
    });
    if (el('btnAttemptWinClose')) el('btnAttemptWinClose').addEventListener('click', function () { global.close(); toast('You can now close this tab.'); });
  }

  /**
   * Bind update banner, theme/button-style segmented toggles, and shared settings save controls.
   * @returns {void}
   */
  function bindPreferenceControls() {
    if (el('btnDismissUpdate')) el('btnDismissUpdate').addEventListener('click', function () { if (el('updateBanner')) el('updateBanner').hidden = true; });
    if (el('btnApplyUpdate')) el('btnApplyUpdate').addEventListener('click', function () {
      if (state.bridgeAvailable) apiPost('/api/update-launch', {}).then(function () { toast('Update launcher opened.'); }).catch(function (err) { toast('Update launch failed: ' + err.message); });
    });
    if (el('topUpdateChip')) el('topUpdateChip').addEventListener('click', function () {
      if (el('updateBanner')) { el('updateBanner').hidden = false; el('updateBanner').scrollIntoView({ behavior: 'smooth', block: 'nearest' }); }
    });
    ['btnThemeSystem', 'btnThemeLight', 'btnThemeDark'].forEach(function (id) {
      var b = el(id);
      if (b) b.addEventListener('click', function () { applyTheme(b.getAttribute('data-theme-choice')); writePrefs(); });
    });
    ['btnStyleDefault', 'btnStyleIcons'].forEach(function (id) {
      var b = el(id);
      if (b) b.addEventListener('click', function () { applyButtonStyle(b.getAttribute('data-style-choice')); writePrefs(); });
    });
    if (el('cfgWingPrefix')) el('cfgWingPrefix').addEventListener('input', function () { this.removeAttribute('title'); });  // typed text is not a suggestion
    if (el('btnSaveSharedSettings')) el('btnSaveSharedSettings').addEventListener('click', function () {
      var wp = el('cfgWingPrefix') ? el('cfgWingPrefix').value.trim().toUpperCase() : '';
      var su = el('cfgSiteUrl') ? el('cfgSiteUrl').value.trim() : '';
      if (wp && !/^[A-Z0-9]{3,10}$/.test(wp)) {
        setInlineAlert('settingsAlert', 'The wing prefix must be 3 to 10 capital letters or numbers (example: 9999ABW).', 'error');
        return;
      }
      setInlineAlert('settingsAlert', '', 'ok');
      writePrefs();
      if (state.bridgeAvailable) {
        apiPost('/api/config', { wingPrefix: wp, siteUrl: su }).then(function () {
          // A saved prefix is no longer a suggestion: clear the tooltip and keep the saved value.
          if (el('cfgWingPrefix')) el('cfgWingPrefix').removeAttribute('title');
          if (state.lastConfig) state.lastConfig.wingPrefix = wp;
          toast('Settings saved.');
        }).catch(function (err) {
          setInlineAlert('settingsAlert', 'Failed to save configuration: ' + err.message, 'error');
        });
      } else {
        toast('Preferences saved locally.');
      }
    });
  }

  // Bind the Copy diagnostics button and record page errors for the diagnostics text.
  function bindDiagnostics() {
    if (el('btnCopyDiagnostics')) el('btnCopyDiagnostics').addEventListener('click', function () { copyDiagnostics(); });
    global.addEventListener('error', function (e) { recordError(e.error || e.message); });
    global.addEventListener('unhandledrejection', function (e) { recordError(e.reason); });
  }

  /**
   * Initialize shared Option C shell state, DOM bindings, initial view, and walkthrough.
   * @param {object} [hooks] - App-defined callback hooks (onViewChange, onConfig, onRefresh, onTutorialComplete).
   * @returns {void}
   */
  function init(hooks) {
    if (hooks && typeof hooks === 'object') {
      Object.keys(hooks).forEach(function (k) {
        if (typeof hooks[k] === 'function') cfg.hooks[k] = hooks[k];
      });
    }
    if (state.initialized) {
      if (state.lastConfig && hooks && typeof hooks.onConfig === 'function') hooks.onConfig(state.lastConfig);
      return;
    }
    state.initialized = true;
    loadManifest();
    readManifestVersion();
    readPrefs();
    applyTheme(state.theme);
    applyButtonStyle(state.buttonStyle);
    bindGlobalKeyAndFocusHandlers();
    bindRailAndModalControls();
    bindPreferenceControls();
    bindDiagnostics();
    var firstNav = document.querySelector('.rail-nav-btn');
    if (firstNav) switchView(firstNav.getAttribute('data-view'));
    initWebBridge();
    if (!state.tutorialDone) openTutorial(false);
  }

  // ---------------------------------------------------------------------------
  // Shared lists (1.7.0): states, search/filter/sort/page, remembered view, CSV export,
  // preview-before-bulk-change and Copy diagnostics. Pure helpers come first so tests can run them.
  // ---------------------------------------------------------------------------
  var SHELL_VERSION = '1.8.0';
  var VIEW_PREFIX = 'rhope_view_';
  var lastError = '';
  var lastErrorTime = '';

  /**
   * Remove names of places from a text: URLs, e-mail addresses and file paths become tags.
   * @param {*} text - Any text, for example the app name.
   * @returns {string} Scrubbed text, at most 200 characters.
   */
  function scrubText(text) {
    var out = String(text == null ? '' : text);
    out = out.replace(/[a-z][a-z0-9+.-]*:\/\/\S+/gi, '[url]');
    out = out.replace(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, '[email]');
    out = out.replace(/\\\\[^\s\\]+(?:\\[^\s\\]*)*/g, '[path]');
    out = out.replace(/[A-Za-z]:[\\/][^\s]*/g, '[path]');
    out = out.replace(/(^|[\s(])\/(?:[\w.~-]+\/)+[\w.~-]*/g, '$1[path]');
    out = out.replace(/\s+/g, ' ').trim();
    return out.length > 200 ? out.slice(0, 200) + '...' : out;
  }

  /**
   * Keep the last error for the diagnostics text. Only the error type, an optional short code and the time
   * are kept. The error message is never kept: it can hold a name, a path or an address.
   * @param {*} err - An Error object, or anything else (then the type is Error).
   * @param {string} [code] - Short code from the app, upper case letters, digits, _ and - (1 to 40); other text is dropped.
   * @returns {void}
   */
  function recordError(err, code) {
    var type = err && typeof err.name === 'string' && /^[A-Za-z][A-Za-z0-9]{0,39}$/.test(err.name) ? err.name : 'Error';
    lastError = type + (typeof code === 'string' && /^[A-Z0-9_-]{1,40}$/.test(code) ? ' ' + code : '');
    lastErrorTime = new Date().toISOString();
  }

  /**
   * Build the diagnostics text: app name and version, shell version, last error type and time. Nothing else.
   * @returns {string} Plain text, one fact per line.
   */
  function buildDiagnostics() {
    return [
      'App: ' + scrubText(cfg.appName) + ' ' + scrubText(cfg.version || 'unknown'),
      'Shell: ' + SHELL_VERSION,
      'Last error: ' + (lastError || 'none') + (lastErrorTime ? ' at ' + lastErrorTime : '')
    ].join('\n');
  }

  /**
   * Copy the diagnostics text to the clipboard and tell the person.
   * @returns {Promise} Resolves with true when the copy worked.
   */
  function copyDiagnostics() {
    var text = buildDiagnostics();
    // Show the result and pass it on.
    var done = function (ok) {
      toast(ok ? 'Diagnostics copied.' : 'Copy failed. Select the text in Help and copy it by hand.');
      return ok;
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(function () { return done(true); }, function () { return done(copyByTextarea(text)); });
    }
    return Promise.resolve(done(copyByTextarea(text)));
  }

  /**
   * Older-browser copy: a hidden text box and the copy command.
   * @param {*} text - Text to copy.
   * @returns {*} True when the copy worked.
   */
  function copyByTextarea(text) {
    var box = document.createElement('textarea');
    box.value = text;
    box.setAttribute('aria-hidden', 'true');
    box.style.position = 'fixed';
    box.style.left = '-9999px';
    document.body.appendChild(box);
    box.select();
    var ok = false;
    try { ok = !!document.execCommand('copy'); } catch (_) { ok = false; }
    document.body.removeChild(box);
    return ok;
  }

  /**
   * Make one safe CSV cell. A text that starts with = + - @ (or a tab or return) gets a leading ' so a
   * spreadsheet never reads it as a formula. Quotes, commas and line breaks are escaped. Numbers stay numbers.
   * @param {*} value - Cell value.
   * @returns {string} CSV text for the cell.
   */
  function csvCell(value) {
    if (value == null) return '';
    var s = String(value);
    if (typeof value !== 'number' && /^[=+\-@\t\r]/.test(s)) s = "'" + s;
    return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  /**
   * Build the CSV text of rows. Columns with csv:false are left out.
   * @param {Array} cols - Column definitions ({key, label}).
   * @param {Array} rows - Row objects.
   * @returns {string} CSV text with CRLF line ends.
   */
  function buildCsv(cols, rows) {
    var use = cols.filter(function (c) { return c.csv !== false; });
    var lines = [use.map(function (c) { return csvCell(c.label || c.key); }).join(',')];
    rows.forEach(function (r) {
      lines.push(use.map(function (c) { return csvCell(cellValue(c, r)); }).join(','));
    });
    return lines.join('\r\n') + '\r\n';
  }

  // Raw value of one cell (a column may give its own text through format).
  function cellValue(col, row) {
    var v = row ? row[col.key] : '';
    return typeof col.format === 'function' ? col.format(v, row) : v;
  }

  // Lower-case text of a cell, for search and filter.
  function cellText(col, row) {
    var v = cellValue(col, row);
    return v == null ? '' : String(v).toLowerCase();
  }

  /**
   * Keep the rows that match the search text (any shown column) and every chosen filter value.
   * @param {Array} rows - All rows.
   * @param {Array} cols - Columns to search.
   * @param {string} text - Search text ('' keeps all).
   * @param {object} filters - Map of column key to wanted text value ('' keeps all).
   * @returns {Array} The matching rows, in the same order.
   */
  function filterRows(rows, cols, text, filters) {
    var needle = String(text || '').trim().toLowerCase();
    var keys = Object.keys(filters || {}).filter(function (k) { return filters[k] !== '' && filters[k] != null; });
    return rows.filter(function (r) {
      for (var i = 0; i < keys.length; i++) {
        if (String(r[keys[i]] == null ? '' : r[keys[i]]) !== String(filters[keys[i]])) return false;
      }
      if (!needle) return true;
      return cols.some(function (c) { return cellText(c, r).indexOf(needle) !== -1; });
    });
  }

  /**
   * Sort rows by one column. The sort is stable. Numbers sort as numbers, other values as text.
   * @param {Array} rows - Rows (not changed).
   * @param {object} col - Column definition, or null for no sort.
   * @param {string} dir - 'asc' or 'desc'.
   * @returns {Array} A new sorted array.
   */
  function sortRows(rows, col, dir) {
    var out = rows.map(function (r, i) { return { r: r, i: i }; });
    if (col) {
      var sign = dir === 'desc' ? -1 : 1;
      out.sort(function (a, b) {
        var x = a.r[col.key], y = b.r[col.key];
        var c = (typeof x === 'number' && typeof y === 'number') ? x - y
          : String(x == null ? '' : x).localeCompare(String(y == null ? '' : y), undefined, { numeric: true, sensitivity: 'base' });
        return c ? c * sign : a.i - b.i;
      });
    }
    return out.map(function (o) { return o.r; });
  }

  /**
   * Cut one page out of the rows.
   * @param {Array} rows - Rows after filter and sort.
   * @param {number} page - Wanted page (1 is first); it is held inside the valid range.
   * @param {number} size - Rows per page.
   * @returns {object} {rows, page, pages, total, from, to} (from and to count from 1; 0 when empty).
   */
  function pageRows(rows, page, size) {
    var per = Math.max(1, size | 0);
    var pages = Math.max(1, Math.ceil(rows.length / per));
    var p = Math.min(Math.max(1, page | 0), pages);
    var start = (p - 1) * per;
    return { rows: rows.slice(start, start + per), page: p, pages: pages, total: rows.length,
      from: rows.length ? start + 1 : 0, to: Math.min(rows.length, start + per) };
  }

  /**
   * Check a stored view against the list setup. Unknown keys and values are dropped.
   * Only sort, hidden columns, page size, page and filters with fixed options are kept: no search text, no row data.
   * @param {object} raw - Parsed storage value.
   * @param {object} setup - {columns, filters, pageSizes}.
   * @returns {object} A clean view object.
   */
  function sanitizeView(raw, setup) {
    var view = { sort: null, hidden: [], pageSize: 0, page: 1, filters: {} };
    if (!raw || typeof raw !== 'object') return view;
    var keys = setup.columns.map(function (c) { return c.key; });
    if (raw.sort && keys.indexOf(raw.sort.key) !== -1) view.sort = { key: raw.sort.key, dir: raw.sort.dir === 'desc' ? 'desc' : 'asc' };
    if (Array.isArray(raw.hidden)) view.hidden = raw.hidden.filter(function (k) { return keys.indexOf(k) !== -1; });
    if (view.hidden.length >= keys.length) view.hidden = [];
    if ((setup.pageSizes || []).indexOf(raw.pageSize) !== -1) view.pageSize = raw.pageSize;
    view.page = Math.max(1, raw.page | 0);
    (setup.filters || []).forEach(function (f) {
      var v = raw.filters ? raw.filters[f.key] : '';
      if (Array.isArray(f.options) && f.options.indexOf(v) !== -1) view.filters[f.key] = v;
    });
    return view;
  }

  // Storage key of one list view. It holds the app slug and the list id only.
  function viewKey(listId) { return VIEW_PREFIX + cfg.slug + '_' + String(listId).replace(/[^\w-]/g, '_') + '_v1'; }

  // Read the stored view of a list ({} when storage is blocked or empty).
  function loadView(listId, setup) {
    try { return sanitizeView(JSON.parse(localStorage.getItem(viewKey(listId)) || 'null'), setup); } catch (_) { return sanitizeView(null, setup); }
  }

  // Store the view of a list. Filters without fixed options and search text are not stored.
  function saveView(listId, view, setup) {
    var keep = { sort: view.sort, hidden: view.hidden, pageSize: view.pageSize, page: view.page, filters: {} };
    (setup.filters || []).forEach(function (f) {
      if (Array.isArray(f.options) && view.filters[f.key]) keep.filters[f.key] = view.filters[f.key];
    });
    try { localStorage.setItem(viewKey(listId), JSON.stringify(keep)); } catch (_) { /* storage blocked: the view is not kept */ }
  }

  /**
   * Make an element with attributes and children (text children use textContent, never markup).
   * @param {string} tag - Tag name.
   * @param {object} [attrs] - Attributes; 'text' sets textContent, 'on' maps event names to handlers.
   * @param {Array} [kids] - Child elements.
   * @returns {Element} The new element.
   */
  function h(tag, attrs, kids) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k];
      if (k === 'text') node.textContent = v;
      else if (k === 'on') Object.keys(v).forEach(function (ev) { node.addEventListener(ev, v[ev]); });
      else if (v !== false && v != null) node.setAttribute(k, v === true ? '' : String(v));
    });
    (kids || []).forEach(function (kid) { if (kid) node.appendChild(kid); });
    return node;
  }

  /**
   * Show one list state in a container: loading, empty, error. Every list in every app uses this.
   * @param {Element} box - Container; its old content is removed.
   * @param {string} kind - 'loading', 'empty' or 'error'.
   * @param {object} [opts] - {title, text, actionLabel, onAction}.
   * @returns {void}
   */
  function renderState(box, kind, opts) {
    var o = opts || {};
    var texts = { loading: 'Loading items', empty: 'No items yet', error: 'The list did not load' };
    var attrs = { 'class': 'list-state list-state--' + kind };
    if (kind === 'error') attrs.role = 'alert';
    else { attrs.role = 'status'; attrs['aria-live'] = 'polite'; }
    if (kind === 'loading') attrs['aria-busy'] = 'true';
    var kids = [];
    if (kind === 'loading') kids.push(h('span', { 'class': 'list-spinner', 'aria-hidden': 'true' }));
    kids.push(h('p', { 'class': 'list-state-title', text: o.title || texts[kind] || '' }));
    if (o.text) kids.push(h('p', { 'class': 'list-state-text', text: o.text }));
    if (o.actionLabel && typeof o.onAction === 'function') {
      kids.push(h('button', { type: 'button', 'class': 'btn', text: o.actionLabel, on: { click: o.onAction } }));
    }
    box.textContent = '';
    box.appendChild(h('div', attrs, kids));
  }

  /**
   * Build the bulk preview dialog once, on first use.
   * @returns {*} The dialog element.
   */
  function ensurePreviewModal() {
    if (el('bulkPreviewModal')) return el('bulkPreviewModal');
    var back = h('button', { type: 'button', 'class': 'btn', id: 'btnBulkCancel', text: 'Cancel' });
    var ok = h('button', { type: 'button', 'class': 'btn btn-primary', id: 'btnBulkConfirm', text: 'Confirm' });
    var box = h('div', { id: 'bulkPreviewModal', 'class': 'modal-backdrop', hidden: true, role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'bulkPreviewTitle' }, [
      h('div', { 'class': 'modal-box' }, [
        h('div', { 'class': 'modal-head' }, [h('h2', { id: 'bulkPreviewTitle', text: 'Check before you change' })]),
        h('div', { 'class': 'modal-scroll-body', id: 'bulkPreviewBody' }),
        h('div', { 'class': 'modal-footer' }, [h('div', { 'class': 'btn-row' }, [back, ok])])
      ])
    ]);
    document.body.appendChild(box);
    return box;
  }

  /**
   * Show what a bulk change will do and wait for a confirm. Nothing changes until the person confirms.
   * @param {object} opts - {title, items: array of text labels, change: text of the change, confirmLabel}.
   * @returns {Promise} Resolves true on confirm; false on Cancel or Esc.
   */
  function previewBulk(opts) {
    var o = opts || {};
    var items = Array.isArray(o.items) ? o.items : [];
    ensurePreviewModal();
    var body = el('bulkPreviewBody');
    var count = items.length;
    var shown = items.slice(0, 100);
    body.textContent = '';
    el('bulkPreviewTitle').textContent = o.title ? String(o.title) : 'Check before you change';
    body.appendChild(h('p', { 'class': 'bulk-count', text: count === 1 ? '1 item will change.' : count + ' items will change.' }));
    if (o.change) body.appendChild(h('p', { text: 'Change: ' + o.change }));
    body.appendChild(h('ul', { 'class': 'bulk-items', 'aria-label': 'Items that will change' }, shown.map(function (t) { return h('li', { text: String(t) }); })));
    if (count > shown.length) body.appendChild(h('p', { 'class': 'field-hint', text: 'And ' + (count - shown.length) + ' more.' }));
    el('btnBulkConfirm').textContent = o.confirmLabel || 'Confirm';
    return new Promise(function (resolve) {
      var answer = false;
      // Close the dialog with the answer; closeModal then settles the promise.
      var finish = function (yes) { answer = yes; closeModal('bulkPreviewModal'); };
      el('btnBulkConfirm').onclick = function () { finish(count > 0); };
      el('btnBulkCancel').onclick = function () { finish(false); };
      state.modalClose.bulkPreviewModal = function () { resolve(answer); };
      openModal('bulkPreviewModal', document.activeElement);
      el('btnBulkCancel').focus();
    });
  }

  /**
   * Make a text file in the page and download it to the device. Nothing is sent anywhere.
   * @param {string} name - File name.
   * @param {string} text - File text.
   * @param {string} type - MIME type.
   * @returns {void}
   */
  function downloadText(name, text, type) {
    var blob = new Blob(['\uFEFF' + text], { type: type || 'text/csv;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = h('a', { href: url, download: name, hidden: true });
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    // Free the file URL after the browser started the download.
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  /**
   * Build the toolbar of a list: search, filters, columns, export and bulk buttons.
   * @param {*} ctl - List controller.
   * @returns {*} The toolbar element.
   */
  function buildToolbar(ctl) {
    var s = ctl.setup;
    var search = h('input', { type: 'search', 'class': 'input list-search', 'data-search-input': true, 'aria-label': 'Search ' + s.label, placeholder: 'Search',
      on: { input: function (e) { ctl.search = e.target.value; ctl.view.page = 1; ctl.render(); } } });
    var bar = h('div', { 'class': 'list-toolbar', id: ctl.id + 'Tools', role: 'group', 'aria-label': s.label + ' tools' }, [search]);
    (s.filters || []).forEach(function (f) {
      var sel = h('select', { 'class': 'input list-filter', 'aria-label': 'Filter by ' + f.label, 'data-filter': f.key,
        on: { change: function (e) { ctl.view.filters[f.key] = e.target.value; ctl.view.page = 1; ctl.render(); } } });
      ctl.filterSelects[f.key] = sel;
      bar.appendChild(sel);
    });
    bar.appendChild(h('button', { type: 'button', 'class': 'btn', id: ctl.id + 'Columns', 'aria-haspopup': 'true', 'aria-expanded': 'false', text: 'Columns',
      on: { click: function () { ctl.toggleColumns(); } } }));
    bar.appendChild(h('button', { type: 'button', 'class': 'btn', id: ctl.id + 'Export', text: 'Export CSV', on: { click: function () { ctl.exportCsv(); } } }));
    (s.bulkActions || []).forEach(function (a) {
      bar.appendChild(h('button', { type: 'button', 'class': 'btn', 'data-bulk': a.id, text: a.label, 'aria-disabled': 'true',
        'data-disabled-reason': 'Select at least one row first.', on: { click: function () { ctl.runBulk(a); } } }));
    });
    return bar;
  }

  /**
   * Fill the filter selects; options come from the setup or from the rows.
   * @param {*} ctl - List controller.
   */
  function fillFilters(ctl) {
    (ctl.setup.filters || []).forEach(function (f) {
      var sel = ctl.filterSelects[f.key];
      var opts = Array.isArray(f.options) ? f.options : uniqueValues(ctl.rows, f.key);
      var cur = ctl.view.filters[f.key] || '';
      sel.textContent = '';
      sel.appendChild(h('option', { value: '', text: 'All ' + f.label }));
      opts.forEach(function (o) { sel.appendChild(h('option', { value: o, text: String(o) })); });
      if (opts.map(String).indexOf(String(cur)) === -1) { cur = ''; ctl.view.filters[f.key] = ''; }
      sel.value = cur;
    });
  }

  // Sorted list of the different values in one column.
  function uniqueValues(rows, key) {
    var seen = {};
    rows.forEach(function (r) { if (r[key] != null && r[key] !== '') seen[String(r[key])] = true; });
    return Object.keys(seen).sort();
  }

  /**
   * Build the table head: sortable column buttons with aria-sort.
   * @param {*} ctl - List controller.
   * @param {*} cols - Columns that are shown.
   * @param {*} rows - Rows of the current page (the select-all box shows checked when all of them are selected).
   * @returns {*} The thead element.
   */
  function buildHead(ctl, cols, rows) {
    var tr = h('tr');
    if ((ctl.setup.bulkActions || []).length) {
      var allOn = rows.length > 0 && rows.every(function (r) { return !!ctl.selected[String(r[ctl.setup.rowKey])]; });
      var box = h('input', { type: 'checkbox', 'aria-label': 'Select all rows on this page', 'data-select-all': true,
        on: { change: function (e) { ctl.selectPage(e.target.checked); } } });
      if (allOn) box.checked = true;
      tr.appendChild(h('th', { scope: 'col', 'class': 'list-check' }, [box]));
    }
    cols.forEach(function (c) {
      var cur = ctl.view.sort && ctl.view.sort.key === c.key ? ctl.view.sort.dir : '';
      var th = h('th', { scope: 'col', 'aria-sort': cur ? (cur === 'asc' ? 'ascending' : 'descending') : (c.sortable === false ? null : 'none') });
      if (c.sortable === false) th.textContent = c.label || c.key;
      else th.appendChild(h('button', { type: 'button', 'class': 'list-sort', text: c.label || c.key, 'data-sort': c.key, on: { click: function () { ctl.sortBy(c.key); } } }));
      tr.appendChild(th);
    });
    return h('thead', {}, [tr]);
  }

  /**
   * Build one table cell. A column may give render(value, row): it returns an element (a status chip, a row button)
   * that is added to the cell, or text. Text is set as text, never as HTML. Search, sort and CSV still use the
   * column's format text, so a drawn cell stays searchable and exportable.
   * @param {object} c - The column.
   * @param {object} r - The row.
   * @returns {HTMLElement} The td element.
   */
  function buildCell(c, r) {
    var v = cellValue(c, r);
    var td = h('td', { text: v == null ? '' : String(v) });
    if (typeof c.render !== 'function') return td;
    var out;
    try { out = c.render(r ? r[c.key] : '', r); } catch (e) { return td; }  // a failing renderer keeps the plain text
    if (out && typeof out === 'object' && out.nodeType === 1) { td.textContent = ''; td.appendChild(out); }
    else if (typeof out === 'string') td.textContent = out;
    return td;
  }

  /**
   * Build the table body for one page of rows.
   * @param {*} ctl - List controller.
   * @param {*} cols - Columns that are shown.
   * @param {*} rows - Rows of this page.
   * @returns {*} The tbody element.
   */
  function buildBody(ctl, cols, rows) {
    var bulk = (ctl.setup.bulkActions || []).length > 0;
    return h('tbody', {}, rows.map(function (r) {
      var id = String(r[ctl.setup.rowKey]);
      var tr = h('tr', { 'data-row': id });
      if (bulk) {
        tr.appendChild(h('td', { 'class': 'list-check' }, [h('input', { type: 'checkbox', 'aria-label': 'Select ' + ctl.rowLabel(r), checked: ctl.selected[id] ? true : false,
          on: { change: function (e) { ctl.select(id, e.target.checked); } } })]));
      }
      cols.forEach(function (c) { tr.appendChild(buildCell(c, r)); });
      return tr;
    }));
  }

  /**
   * Build the pager: status line, rows-per-page choice, and Previous and Next buttons.
   * @param {Object} ctl - The list controller.
   * @param {Object} pg - The page facts (from, to, total, page, pages).
   * @returns {HTMLElement} The pager element.
   */
  function buildPager(ctl, pg) {
    var label = pg.total ? 'Showing ' + pg.from + ' to ' + pg.to + ' of ' + pg.total + '. Page ' + pg.page + ' of ' + pg.pages + '.' : 'Showing 0 items.';
    var prev = h('button', { type: 'button', 'class': 'btn', text: 'Previous', 'aria-label': 'Previous page', 'aria-disabled': pg.page <= 1 ? 'true' : 'false',
      'data-disabled-reason': 'You are on the first page.', on: { click: function () { ctl.goPage(pg.page - 1); } } });
    var next = h('button', { type: 'button', 'class': 'btn', text: 'Next', 'aria-label': 'Next page', 'aria-disabled': pg.page >= pg.pages ? 'true' : 'false',
      'data-disabled-reason': 'You are on the last page.', on: { click: function () { ctl.goPage(pg.page + 1); } } });
    var size = h('select', { 'class': 'input list-size', 'aria-label': 'Rows per page',
      on: { change: function (e) { ctl.view.pageSize = parseInt(e.target.value, 10); ctl.view.page = 1; ctl.render(); } } },
      ctl.setup.pageSizes.map(function (n) { return h('option', { value: n, text: n + ' per page', selected: n === ctl.view.pageSize }); }));
    return h('div', { 'class': 'list-pager' }, [h('span', { 'class': 'list-status', role: 'status', 'aria-live': 'polite', text: label }), h('div', { 'class': 'btn-row' }, [size, prev, next])]);
  }

  /**
   * Create one shared list. It shows states, search, filters, sort, columns, pages, CSV export and bulk actions,
   * and keeps the view (sort, columns, page, filters with fixed options) in this page's local storage.
   * @param {object} setup - {id, label, mount (element or id), columns [{key,label,sortable,csv,format,render(value,row)}], rowKey,
   *   filters [{key,label,options}], pageSizes, bulkActions [{id,label,change,confirmLabel,run(items)}],
   *   rowText(row), emptyText, onRetry}.
   * @returns {object} Controller: setRows, setLoading, setError, refresh, getView.
   */
  function createList(setup) {
    var s = setup;
    s.pageSizes = s.pageSizes || [10, 25, 50, 100];
    var mount = typeof s.mount === 'string' ? el(s.mount) : s.mount;
    var ctl = { setup: s, id: String(s.id).replace(/[^\w-]/g, '_'), rows: [], search: '', selected: {}, filterSelects: {}, status: 'loading' };
    ctl.view = loadView(ctl.id, s);
    if (!ctl.view.pageSize) ctl.view.pageSize = s.pageSizes[1] || s.pageSizes[0];
    var bar = buildToolbar(ctl);
    var colMenu = h('div', { 'class': 'list-colmenu card', id: ctl.id + 'ColMenu', hidden: true, role: 'group', 'aria-label': 'Choose columns' });
    var area = h('div', { 'class': 'table-wrap' });
    mount.textContent = '';
    [bar, colMenu, area].forEach(function (n) { mount.appendChild(n); });
    attachActions(ctl, colMenu, area);
    ctl.render();
    return ctl.api;
  }

  // The visible rows after search, filter and sort (all pages).
  function visibleRows(ctl) {
    var shown = ctl.setup.columns.filter(function (c) { return ctl.view.hidden.indexOf(c.key) === -1; });
    var col = ctl.view.sort ? ctl.setup.columns.filter(function (c) { return c.key === ctl.view.sort.key; })[0] : null;
    return { cols: shown, rows: sortRows(filterRows(ctl.rows, shown, ctl.search, ctl.view.filters), col, ctl.view.sort ? ctl.view.sort.dir : 'asc') };
  }

  /**
   * Add the actions and the render function to a list controller.
   * @param {*} ctl - List controller.
   * @param {*} colMenu - Column choice element.
   * @param {*} area - Table area element.
   */
  function attachActions(ctl, colMenu, area) {
    var s = ctl.setup;
    ctl.rowLabel = function (r) { return typeof s.rowText === 'function' ? String(s.rowText(r)) : String(r[s.rowKey]); };
    ctl.select = function (id, on) { if (on) ctl.selected[id] = true; else delete ctl.selected[id]; ctl.updateBulk(); };
    ctl.selectPage = function (on) {
      var pg = pageRows(visibleRows(ctl).rows, ctl.view.page, ctl.view.pageSize);
      pg.rows.forEach(function (r) { ctl.select(String(r[s.rowKey]), on); });
      ctl.render();
    };
    ctl.goPage = function (p) { ctl.view.page = p; ctl.render(); };
    ctl.sortBy = function (key) {
      var cur = ctl.view.sort;
      ctl.view.sort = (cur && cur.key === key) ? { key: key, dir: cur.dir === 'asc' ? 'desc' : 'asc' } : { key: key, dir: 'asc' };
      ctl.render();
      var again = area.querySelector('[data-sort="' + key + '"]');
      if (again) again.focus();
    };
    ctl.toggleColumns = function () {
      colMenu.hidden = !colMenu.hidden;
      el(ctl.id + 'Columns').setAttribute('aria-expanded', String(!colMenu.hidden));
      if (!colMenu.hidden) { buildColumnMenu(ctl, colMenu); var first = colMenu.querySelector('input'); if (first) first.focus(); }
    };
    colMenu.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !colMenu.hidden) { e.stopPropagation(); ctl.toggleColumns(); el(ctl.id + 'Columns').focus(); }
    });
    ctl.exportCsv = function () {
      var v = visibleRows(ctl);
      downloadText((cfg.slug + '-' + ctl.id + '.csv').replace(/[^\w.-]/g, '_'), buildCsv(v.cols, v.rows));
      toast('CSV file saved to your Downloads folder.');
    };
    ctl.updateBulk = function () {
      var n = Object.keys(ctl.selected).length;
      (s.bulkActions || []).forEach(function (a) {
        var b = el(ctl.id + 'Tools').querySelector('[data-bulk="' + a.id + '"]');
        if (b) b.setAttribute('aria-disabled', n ? 'false' : 'true');
      });
    };
    ctl.runBulk = function (a) { runBulkAction(ctl, a); };
    ctl.render = function () { renderList(ctl, area); };
    ctl.api = makeListApi(ctl);
  }

  /**
   * Build the column choice menu (check boxes; one column always stays).
   * @param {*} ctl - List controller.
   * @param {*} menu - Menu element.
   */
  function buildColumnMenu(ctl, menu) {
    menu.textContent = '';
    ctl.setup.columns.forEach(function (c) {
      var on = ctl.view.hidden.indexOf(c.key) === -1;
      var box = h('input', { type: 'checkbox', checked: on, id: ctl.id + 'Col_' + c.key, on: { change: function (e) {
        var hid = ctl.view.hidden.filter(function (k) { return k !== c.key; });
        if (!e.target.checked) hid.push(c.key);
        if (hid.length >= ctl.setup.columns.length) { e.target.checked = true; toast('Keep at least one column.'); return; }
        ctl.view.hidden = hid;
        ctl.render();
      } } });
      menu.appendChild(h('label', { 'class': 'list-colopt', 'for': ctl.id + 'Col_' + c.key }, [box, h('span', { text: ' ' + (c.label || c.key) })]));
    });
  }

  // Run one bulk action: preview, confirm, then run. Nothing changes before the confirm.
  function runBulkAction(ctl, a) {
    var items = ctl.rows.filter(function (r) { return ctl.selected[String(r[ctl.setup.rowKey])]; });
    if (!items.length) { toast('Select at least one row first.'); return Promise.resolve(false); }
    var change = typeof a.change === 'function' ? a.change(items) : a.change;
    return previewBulk({ title: a.label, items: items.map(ctl.rowLabel), change: change, confirmLabel: a.confirmLabel || a.label }).then(function (yes) {
      if (!yes) return false;
      return Promise.resolve(a.run(items)).then(function () { ctl.selected = {}; ctl.render(); return true; });
    }).catch(function (err) { recordError(err); toast('The change failed. Nothing more was changed.'); return false; });
  }

  /**
   * Make the public controller of one list.
   * @param {*} ctl - List controller.
   * @returns {*} Object with setRows, setLoading, setError, refresh and more.
   */
  function makeListApi(ctl) {
    return {
      setRows: function (rows) { ctl.rows = Array.isArray(rows) ? rows.slice() : []; ctl.status = 'ready'; ctl.selected = {}; ctl.render(); },
      setLoading: function () { ctl.status = 'loading'; ctl.render(); },
      setError: function (message, code) { ctl.status = 'error'; ctl.errorText = message; recordError(null, code); ctl.render(); },
      refresh: function () { ctl.render(); },
      getView: function () { return JSON.parse(JSON.stringify(ctl.view)); },
      getVisibleRows: function () { return visibleRows(ctl).rows; },
      select: function (id, on) { ctl.select(String(id), on); },
      exportCsv: function () { ctl.exportCsv(); },
      runBulk: function (id) {
        var a = (ctl.setup.bulkActions || []).filter(function (x) { return x.id === id; })[0];
        return a ? runBulkAction(ctl, a) : Promise.resolve(false);
      }
    };
  }

  /**
   * Draw the list for its current state, then store the view.
   * @param {*} ctl - List controller.
   * @param {*} area - Table area element.
   */
  function renderList(ctl, area) {
    var s = ctl.setup;
    var focusKey = focusToken(area);
    fillFilters(ctl);
    if (ctl.status === 'loading') { renderState(area, 'loading', { text: 'Wait while the list loads.' }); return; }
    if (ctl.status === 'error') {
      renderState(area, 'error', { text: ctl.errorText || 'Try again. If it keeps failing, copy the diagnostics from Help.', actionLabel: 'Try again', onAction: s.onRetry });
      return;
    }
    if (!ctl.rows.length) { renderState(area, 'empty', { text: s.emptyText || '' }); return; }
    var v = visibleRows(ctl);
    if (!v.rows.length) {
      // The button clears the search text and the filters.
      renderState(area, 'empty', { title: 'No items match', text: 'Change the search or the filters.',
        actionLabel: 'Clear search and filters', onAction: function () { clearSearchAndFilters(ctl); } });
      return;
    }
    var pg = pageRows(v.rows, ctl.view.page, ctl.view.pageSize);
    ctl.view.page = pg.page;
    var table = h('table', { 'class': 'data-table', 'aria-label': s.label }, [buildHead(ctl, v.cols, pg.rows), buildBody(ctl, v.cols, pg.rows)]);
    area.textContent = '';
    area.appendChild(table);
    area.appendChild(buildPager(ctl, pg));
    ctl.updateBulk();
    saveView(ctl.id, ctl.view, s);
    restoreFocus(area, focusKey);
  }

  // Clear the search text and the filters of a list, then redraw it.
  function clearSearchAndFilters(ctl) {
    ctl.search = '';
    ctl.view.filters = {};
    var box = el(ctl.id + 'Tools').querySelector('.list-search');
    if (box) box.value = '';
    ctl.render();
  }

  // Note which control in the list has focus, so a redraw can give it back.
  function focusToken(area) {
    var a = document.activeElement;
    if (!a || !area.contains(a)) return null;
    return a.getAttribute('data-sort') ? ['data-sort', a.getAttribute('data-sort')] : (a.getAttribute('aria-label') ? ['aria-label', a.getAttribute('aria-label')] : null);
  }

  // Give focus back to the same control after a redraw (a person using the keyboard keeps their place).
  function restoreFocus(area, token) {
    if (!token) return;
    var nodes = area.querySelectorAll('[' + token[0] + ']');
    for (var i = 0; i < nodes.length; i++) {
      if (nodes[i].getAttribute(token[0]) === token[1]) { nodes[i].focus(); return; }
    }
  }

  global.RhopeShell = {
    init: init, esc: esc, toast: toast, setInlineAlert: setInlineAlert,
    switchView: switchView, openModal: openModal, closeModal: closeModal,
    openTutorial: openTutorial, applyTheme: applyTheme, applyButtonStyle: applyButtonStyle,
    apiGet: apiGet, apiPost: apiPost, whoami: whoami,
    createList: createList, renderState: renderState, previewBulk: previewBulk, downloadText: downloadText,
    copyDiagnostics: copyDiagnostics, buildDiagnostics: buildDiagnostics, recordError: recordError,
    shellVersion: SHELL_VERSION,
    tools: { csvCell: csvCell, buildCsv: buildCsv, filterRows: filterRows, sortRows: sortRows, pageRows: pageRows,
      sanitizeView: sanitizeView, scrubText: scrubText, viewKey: viewKey },
    get signedInUser() { return state.signedInUser; }, getState: function () { return state; }
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      if (!global.__RHOPE_MANUAL_INIT__ && !state.initialized) init({});
    });
  } else if (!global.__RHOPE_MANUAL_INIT__ && !state.initialized) {
    init({});
  }
})(window);

/* ---------------------------------------------------------------------------
 * Collapsible sections (layout system 2026-12-10): window.ShellCollapse.
 * A card with data-collapse="<app>.<screen>.<section>" and a .card-head that holds its .card-title gets a chevron
 * toggle on the title. The open or closed state is kept per section in localStorage (key shell.collapse.<section>).
 * Every section is open until the person closes it. Call window.ShellCollapse.init(root) after rendering new cards.
 * Writes: localStorage UI state only.
 * ------------------------------------------------------------------------- */
(function (global) {
  'use strict';
  var KEY = 'shell.collapse.';

  // Read the saved state of one section ('1' = closed), or null when storage is blocked or empty.
  function read(k) { try { return global.localStorage.getItem(KEY + k); } catch (e) { return null; } }

  // Save the state of one section; blocked storage only means the state is not kept.
  function write(k, v) { try { global.localStorage.setItem(KEY + k, v); } catch (e) { /* storage blocked: state is not kept */ } }

  // Show a card open or closed and tell assistive technology through aria-expanded.
  function setState(card, btn, collapsed) {
    card.classList.toggle('is-collapsed', collapsed);
    btn.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
  }

  /**
   * Add the chevron toggle to one card once: the card title moves into the toggle button.
   * @param {Element} card - a .card[data-collapse] element.
   * @returns {void}
   */
  function enhance(card) {
    if (card.getAttribute('data-collapse-ready') === '1') return;
    var head = card.querySelector(':scope > .card-head');
    var title = head ? head.querySelector('.card-title') : null;
    if (!head || !title) return;
    card.setAttribute('data-collapse-ready', '1');
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'collapse-toggle';
    btn.innerHTML = '<svg class="chev" viewBox="0 0 16 16" aria-hidden="true"><path d="M4 6l4 4 4-4"/></svg>';
    title.parentNode.insertBefore(btn, title);
    btn.appendChild(title);
    var key = card.getAttribute('data-collapse');
    setState(card, btn, read(key) === '1');
    btn.addEventListener('click', function () {
      var collapsed = !card.classList.contains('is-collapsed');
      setState(card, btn, collapsed);
      write(key, collapsed ? '1' : '0');
    });
  }

  // Enhance every collapsible card under root (the whole page when root is not given).
  function init(root) {
    var cards = (root || document).querySelectorAll('.card[data-collapse]');
    for (var i = 0; i < cards.length; i++) enhance(cards[i]);
  }

  global.ShellCollapse = { init: init };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { init(document); });
  else init(document);
})(window);

/* ---------------------------------------------------------------------------
 * Polish helpers (layout system 2026-12-10): window.ShellQol. Each one is opt-in by an attribute or a call:
 *   <button class="copy-btn" data-copy="text">  copies the text (an icon and the name "Copy" are added);
 *   <time data-rel datetime="YYYY-MM-DD">        gets "in 3 days", "Due today" or "2 days overdue" under it;
 *   .page-head.sticky                            gets .is-stuck while it sticks;
 *   ShellQol.stamp(el)                           writes "Updated HH:MM" (call it when data loads or refreshes);
 *   ShellQol.undo(message, onUndo, onCommit)     shows an Undo bar for 5 s, then runs onCommit;
 *   the "/" key focuses the screen's search field ([data-search], .list-search, type=search); Esc closes .menu.
 * Call ShellQol.init(root) after rendering new content.
 * Network: none. Writes: the clipboard, only when the person selects a copy button.
 * ------------------------------------------------------------------------- */
(function (global) {
  'use strict';
  var DAY = 86400000;
  var UNDO_MS = 5000;
  var COPY_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>';
  var pending = null;

  // Two-digit number for clock times.
  function pad(n) { return (n < 10 ? '0' : '') + n; }

  /**
   * Add the relative date line under each <time data-rel datetime="YYYY-MM-DD"> that does not have one yet.
   * @param {Element|Document} root - where to look.
   * @returns {void}
   */
  function relDates(root) {
    var els = (root || document).querySelectorAll('time[data-rel]');
    var today = new Date();
    today.setHours(0, 0, 0, 0);
    for (var i = 0; i < els.length; i++) {
      var t = els[i];
      if (t.getAttribute('data-rel-done') === '1') continue;
      // The date part only (a datetime with a time keeps its YYYY-MM-DD prefix); a date that does not exist is skipped.
      var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(t.getAttribute('datetime') || '');
      if (!m) continue;
      var due = new Date(+m[1], +m[2] - 1, +m[3]);
      if (isNaN(due.getTime()) || due.getMonth() !== +m[2] - 1 || due.getDate() !== +m[3]) continue;
      var days = Math.round((due - today) / DAY);
      var s = document.createElement('span');
      s.className = 'rel-date';
      if (days < 0) { s.textContent = (-days) + (days === -1 ? ' day' : ' days') + ' overdue'; s.className += ' is-overdue'; }
      else if (days === 0) { s.textContent = 'Due today'; s.className += ' is-soon'; }
      else { s.textContent = 'in ' + days + (days === 1 ? ' day' : ' days'); if (days <= 3) s.className += ' is-soon'; }
      t.setAttribute('data-rel-done', '1');
      t.parentNode.insertBefore(s, t.nextSibling);
    }
  }

  // Make each [data-copy] button under root copy its text.
  function copyButtons(root) {
    var els = (root || document).querySelectorAll('[data-copy]:not([data-copy-ready])');
    for (var i = 0; i < els.length; i++) bindCopy(els[i]);
  }

  /**
   * Bind one copy button: its name, tooltip and icon when missing, and the click that writes the clipboard.
   * The tooltip and a polite live region say "Copied" or "Copy failed" for 1.5 s.
   * @param {Element} b - the button.
   * @returns {void}
   */
  function bindCopy(b) {
    b.setAttribute('data-copy-ready', '1');
    if (!b.getAttribute('aria-label')) b.setAttribute('aria-label', 'Copy');
    if (!b.title) b.title = 'Copy';
    if (!b.innerHTML.trim()) b.innerHTML = COPY_ICON;
    b.addEventListener('click', function () {
      try {
        navigator.clipboard.writeText(b.getAttribute('data-copy')).then(function () { tell('Copied'); }, function () { tell('Copy failed'); });
      } catch (e) { tell('Copy failed'); }
    });
    // Show the result in the tooltip and say it once to a screen reader; the tooltip goes back to "Copy" after 1.5 s.
    function tell(text) {
      b.title = text;
      announce(text);
      // After 1.5 s, put the tooltip back to "Copy".
      setTimeout(function () { b.title = 'Copy'; }, 1500);
    }
  }

  /**
   * Say a short result to a screen reader through one shared polite live region (made on first use).
   * @param {string} text - the words to say, such as "Copied".
   * @returns {void}
   */
  function announce(text) {
    var live = document.getElementById('shellQolLive');
    if (!live) {
      live = document.createElement('div');
      live.id = 'shellQolLive';
      live.className = 'sr-only';
      live.setAttribute('aria-live', 'polite');
      document.body.appendChild(live);
    }
    live.textContent = '';
    // Set the text a moment after clearing it, so a screen reader says the same words again.
    setTimeout(function () { live.textContent = text; }, 50);
  }

  // Write "Updated HH:MM" into el (a <time class="updated-at">) for the time given, or now.
  function stamp(el, when) {
    if (!el) return;
    var d = when || new Date();
    el.textContent = 'Updated ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
    el.setAttribute('datetime', d.toISOString());
  }

  // Run the waiting commit at once (a new undo bar replaces the old one, so the earlier removal is kept, not lost).
  function flushPending() {
    if (!pending) return;
    var p = pending;
    pending = null;
    clearTimeout(p.timer);
    if (p.bar.parentNode) p.bar.parentNode.removeChild(p.bar);
    if (p.onCommit) p.onCommit();
  }

  /**
   * Show the Undo bar after a removal that the page can undo. onCommit runs after 5 s, or at once when the next
   * undo bar replaces this one; onUndo runs when the person selects Undo, and then onCommit never runs.
   * @param {string} message - what was done, for example "Site removed."
   * @param {Function} onUndo - puts the item back in the page.
   * @param {Function} onCommit - makes the change for good (the bridge call).
   * @returns {void}
   */
  function undo(message, onUndo, onCommit) {
    flushPending();
    var bar = document.createElement('div');
    bar.className = 'undo-bar';
    bar.setAttribute('role', 'status');
    var span = document.createElement('span');
    span.textContent = message;
    bar.appendChild(span);
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.textContent = 'Undo';
    bar.appendChild(btn);
    document.body.appendChild(bar);
    var mine = { bar: bar, onCommit: onCommit, timer: setTimeout(flushPending, UNDO_MS) };
    pending = mine;
    btn.addEventListener('click', function () {
      if (pending !== mine) return;
      pending = null;
      clearTimeout(mine.timer);
      if (bar.parentNode) bar.parentNode.removeChild(bar);
      if (onUndo) onUndo();
    });
  }

  // Watch each .page-head.sticky once, so it gets .is-stuck while it sticks.
  function stickyHeads() {
    var heads = document.querySelectorAll('.page-head.sticky');
    if (!heads.length || !('IntersectionObserver' in global)) return;
    for (var i = 0; i < heads.length; i++) watchHead(heads[i]);
  }

  // Put a 1 px sentinel above one sticky page head; the head is stuck when the sentinel scrolls out of view.
  function watchHead(h) {
    if (h.getAttribute('data-stick-ready') === '1') return;
    h.setAttribute('data-stick-ready', '1');
    var s = document.createElement('div');
    s.className = 'sticky-sentinel';
    s.setAttribute('aria-hidden', 'true');
    h.parentNode.insertBefore(s, h);
    new IntersectionObserver(function (e) { h.classList.toggle('is-stuck', !e[0].isIntersecting); }).observe(s);
  }

  // Apply every helper under root (the whole page when root is not given).
  function init(root) { relDates(root); copyButtons(root); stickyHeads(); }

  /**
   * Keyboard: "/" (when not typing) focuses the first search field of the visible screen; Esc closes open menus.
   * @param {KeyboardEvent} e - the key event.
   * @returns {void}
   */
  function onKey(e) {
    var tag = (e.target && e.target.tagName) || '';
    var typing = /INPUT|TEXTAREA|SELECT/.test(tag) || (e.target && e.target.isContentEditable);
    // While a dialog is open, "/" belongs to the dialog, not to the screen behind it.
    var dialogOpen = document.querySelector('.modal-backdrop:not([hidden]), [role="dialog"][open], dialog[open]');
    if (e.key === '/' && !typing && !dialogOpen) {
      var v = '.view-section:not([hidden]) ';
      var found = document.querySelectorAll(v + 'input[type="search"], ' + v + '.list-search, ' + v + 'input[data-search]');
      if (found.length) { e.preventDefault(); found[0].focus(); }
    } else if (e.key === 'Escape') {
      var open = document.querySelectorAll('details.menu[open]');
      for (var i = 0; i < open.length; i++) open[i].removeAttribute('open');
    }
  }

  document.addEventListener('keydown', onKey);
  global.ShellQol = { init: init, stamp: stamp, undo: undo };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { init(document); });
  else init(document);
})(window);
