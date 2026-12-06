/* In-browser DOM, WCAG AA contrast, Option C chrome, tutorial, and G10 stress audit helpers.
 * Loaded by scripts/check_app_playwright.py during headless Chromium verification.
 * Prevents: JS/CSS visual regressions, contrast defects, missing tutorial hero, and text-overflow clipping.
 * Network: none.
 * Writes: none.
 * Credentials: none.
 */
(function (global) {
  'use strict';

  /**
   * Build color parser and WCAG relative luminance contrast evaluator on canvas.
   * @returns {object} Helper functions for RGBA parsing, compositing, luminance, and contrast ratio.
   */
  function createColorHelpers() {
    var cx = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    // Parse CSS color string via 1x1 canvas pixel readback.
    function parse(c) {
      cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1);
      var d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255];
    }
    // Alpha-blend foreground RGBA over opaque background RGBA.
    function blend(fg, bg) { return [0, 1, 2].map(function (i) { return fg[i] * fg[3] + bg[i] * (1 - fg[3]); }); }
    // Linearize a single sRGB channel for relative luminance.
    function srgb(v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }
    // Compute WCAG relative luminance of RGB triplet.
    function lum(rgb) { return 0.2126 * srgb(rgb[0]) + 0.7152 * srgb(rgb[1]) + 0.0722 * srgb(rgb[2]); }
    // Compute WCAG contrast ratio between two RGB triplets.
    function ratio(a, b) {
      var sorted = [lum(a), lum(b)].sort(function (p, q) { return q - p; });
      return (sorted[0] + 0.05) / (sorted[1] + 0.05);
    }
    return { parse: parse, blend: blend, ratio: ratio };
  }

  // Return true when element is rendered and visible inside viewport tree.
  function isVisible(el) {
    if (!el || el.closest('[hidden]')) return false;
    var r = el.getBoundingClientRect();
    var s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && Number(s.opacity) > 0;
  }

  /**
   * Walk ancestor elements to find effective opaque background color behind an element.
   * @param {Element} el - Target DOM element.
   * @param {Function} parse - CSS color parser function.
   * @param {Array} canvasBg - Default dark/light page background RGBA array.
   * @returns {Array|null} Effective opaque RGBA array or null if gradient/image background present.
   */
  function resolveBg(el, parse, canvasBg) {
    for (var e = el; e; e = e.parentElement) {
      var s = getComputedStyle(e);
      if (s.backgroundImage && s.backgroundImage !== 'none') return null;
      var c = parse(s.backgroundColor);
      if (c[3] >= 0.99) return c;
    }
    return canvasBg;
  }

  /**
   * Collect all visible text nodes that fail WCAG AA contrast thresholds.
   * @param {object} ch - Color helpers object from createColorHelpers().
   * @param {Array} canvasBg - Root page fallback background RGBA.
   * @returns {Array} List of contrast failure objects.
   */
  function collectContrastFails(ch, canvasBg) {
    var fails = [];
    var seen = new Set();
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (var n = w.nextNode(); n; n = w.nextNode()) {
      var el = n.parentElement;
      if (!el || seen.has(el) || !n.textContent.trim() || !isVisible(el)) continue;
      seen.add(el);
      var s = getComputedStyle(el);
      if (parseFloat(s.fontSize) < 1) continue;
      var bg = resolveBg(el, ch.parse, canvasBg);
      if (!bg) continue;
      var fg = ch.blend(ch.parse(s.color), bg);
      var sz = parseFloat(s.fontSize);
      var bold = parseFloat(s.fontWeight) >= 700 || s.fontWeight === 'bold';
      var minR = (sz >= 24 || (sz >= 18.66 && bold)) ? 3.0 : 4.5;
      var cr = ch.ratio(fg, bg);
      if (cr < minR) fails.push({ tag: el.tagName + '#' + (el.id || ''), cr: Number(cr.toFixed(2)), minR: minR, txt: n.textContent.trim().slice(0, 40) });
    }
    return fails;
  }

  /**
   * Collect visible interactive controls below the 24x24px minimum target threshold.
   * @returns {Array} List of small target descriptor objects.
   */
  function collectSmallTargets() {
    var smallTargets = [];
    document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[tabindex]').forEach(function (el) {
      if (!isVisible(el) || Number(el.getAttribute('tabindex')) < 0 || el.classList.contains('skip-link')) return;
      var r = el.getBoundingClientRect();
      if (r.width < 23.5 || r.height < 23.5) smallTargets.push({ tag: el.tagName + '#' + (el.id || ''), w: Math.round(r.width), h: Math.round(r.height) });
    });
    return smallTargets;
  }

  /**
   * Measure Option C 64px top band height and close button right/vertical alignment.
   * @returns {object} Object with boolean bandOk and diagnostic string bandMsg.
   */
  function measureTopBand() {
    var band = document.querySelector('.app-top-band');
    var closeBtn = document.getElementById('btnBandClose') || document.querySelector('.app-top-band .btn-danger');
    if (!band || !closeBtn || !isVisible(band) || !isVisible(closeBtn)) {
      return { bandOk: false, bandMsg: 'missing .app-top-band or close button' };
    }
    var br = band.getBoundingClientRect();
    var cr = closeBtn.getBoundingClientRect();
    var cs = getComputedStyle(closeBtn);
    var dy = Math.abs((br.top + (br.height - 3) / 2) - (cr.top + cr.height / 2));
    var rInset = br.right - cr.right;
    var ok = cs.position !== 'fixed' && Math.abs(br.height - 64) <= 3 && cr.width >= 38 && cr.height >= 38 && dy <= 5 && rInset >= 8 && rInset <= 24;
    return { bandOk: ok, bandMsg: 'bandH=' + br.height + ' close=' + cr.width + 'x' + cr.height + ' dy=' + dy.toFixed(1) + ' pos=' + cs.position + ' inset=' + rInset.toFixed(1) };
  }

  /**
   * Measure viewport overflow, WCAG AA contrast, target sizes, Option C chrome, and Sun/Moon toggle exclusivity.
   * @returns {object} Complete layout and accessibility audit dictionary.
   */
  function measureChromeAndContrast() {
    var ch = createColorHelpers();
    var dark = document.documentElement.getAttribute('data-theme') === 'dark'
      || (document.documentElement.getAttribute('data-theme') !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches);
    var canvasBg = dark ? [11, 18, 32, 1] : [242, 245, 249, 1];
    var bandInfo = measureTopBand();
    var sun = document.querySelector('.rail-icon-btn .ico-sun');
    var moon = document.querySelector('.rail-icon-btn .ico-moon');
    var sunVis = sun ? getComputedStyle(sun).display !== 'none' : false;
    var moonVis = moon ? getComputedStyle(moon).display !== 'none' : false;
    return {
      overflowPx: Math.max(0, Math.round(document.documentElement.scrollWidth - window.innerWidth)),
      contrastFails: collectContrastFails(ch, canvasBg),
      smallTargets: collectSmallTargets(),
      bandOk: bandInfo.bandOk,
      bandMsg: bandInfo.bandMsg,
      sunMoonExclusive: (sunVis !== moonVis),
      sunVis: sunVis,
      moonVis: moonVis,
      railHasBrand: Boolean(document.querySelector('.rail .band-logo, .rail .rail-brand'))
    };
  }

  /**
   * Verify initial 128px tutorial auto-launch and inject G10 long-text stress payloads.
   * @returns {object} Tutorial and overflow stress verification dictionary.
   */
  function checkTutorialAndStress() {
    var tutModal = document.getElementById('tutorialModal');
    var tutLogos = Array.prototype.slice.call(document.querySelectorAll('#tutorialModal .tut-logo')).filter(function (e) { return getComputedStyle(e).display !== 'none'; });
    var logoSizeOk = tutLogos.length === 1 && tutLogos[0].getBoundingClientRect().width >= 120 && tutLogos[0].getBoundingClientRect().height >= 120;
    var stressOk = true;
    var stressMsg = 'ok';
    var alertEl = document.getElementById('settingsAlert');
    var viewSettings = document.getElementById('viewSettings');
    if (alertEl && viewSettings) {
      var prevViewHidden = viewSettings.hidden;
      viewSettings.hidden = false;
      alertEl.textContent = 'Duplicate publication violation between '
        + 'long-publication-identifier-exceeding-normal-limits-AFI-90-161-Supplemental-Guidance-Vol-2 '
        + 'and target list item on <site> endpoint ' + 'X'.repeat(120);
      alertEl.hidden = false;
      var ar = alertEl.getBoundingClientRect();
      if (ar.height < 36 || alertEl.scrollWidth > alertEl.clientWidth + 3) {
        stressOk = false;
        stressMsg = 'inlineAlert h=' + ar.height + ' sw=' + alertEl.scrollWidth + ' cw=' + alertEl.clientWidth;
      }
      var mailIn = document.getElementById('cfgSiteUrl');
      if (mailIn) mailIn.value = 'orgbox.verylongorganizationaddress.unit@org.example.invalid';
      if (document.documentElement.scrollWidth > window.innerWidth + 1) {
        stressOk = false;
        stressMsg = 'stress overflow=' + (document.documentElement.scrollWidth - window.innerWidth);
      }
      alertEl.hidden = true;
      viewSettings.hidden = prevViewHidden;
    }
    return {
      tutOpenOnFirstLoad: Boolean(tutModal && !tutModal.hidden),
      tutLogo128Ok: logoSizeOk,
      stressOk: stressOk,
      stressMsg: stressMsg
    };
  }

  global.__RHOPE_AUDIT__ = {
    measureChromeAndContrast: measureChromeAndContrast,
    checkTutorialAndStress: checkTutorialAndStress
  };
})(window);
