/* In-browser layout measurement for one app screen (docs/standards/app-layout-rules.md).
 * Loaded by scripts/check_app_layout.py; it measures the visible view and returns numbers and findings.
 * Prevents: horizontal overflow, uneven rows of controls, row buttons of unequal width, table text off the button
 * centre line, inputs without a visible label, two primary buttons on one screen, and High Contrast (forced colors)
 * states that lose their shape (selected rows, switches, progress bars).
 * Network: none.
 * Writes: none.
 * Credentials: none.
 */
(function (global) {
  'use strict';

  var ROW_SEL = '.field-row, .edit-row, .toolbar, .row-actions';
  var ROW_ITEM_SEL = 'input:not([type=checkbox]):not([type=radio]):not([type=file]):not([type=hidden]), select, .btn';
  var FIELD_SEL = 'input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=file]), select, textarea';
  var TOOL_ROWS = '.toolbar, .list-toolbar, .list-pager';

  // True when the element has a box on the screen and is not hidden by visibility.
  function vis(n) {
    if (!n) return false;
    var r = n.getBoundingClientRect();
    var cs = getComputedStyle(n);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none';
  }

  // Short readable name of an element for a finding line.
  function nameOf(n) {
    if (n.id) return '#' + n.id;
    var cls = String(n.className || '').trim().split(/\s+/)[0];
    return n.tagName.toLowerCase() + (cls ? '.' + cls : '');
  }

  // Visible elements under root that match sel.
  function visAll(root, sel) {
    return Array.prototype.slice.call(root.querySelectorAll(sel)).filter(vis);
  }

  /**
   * Decide whether a form control has a label a person can see.
   * @param {Element} n - input, select or textarea.
   * @returns {boolean} true for label[for], a wrapping label, aria-labelledby to visible text, a .field label,
   *   or aria-label on a control inside a table cell or a tool row (the column head or the row names it).
   */
  function hasVisibleLabel(n) {
    if (n.id) {
      var forLbls = document.querySelectorAll('label[for="' + n.id.replace(/"/g, '\\"') + '"]');
      for (var i = 0; i < forLbls.length; i++) if (vis(forLbls[i]) && forLbls[i].textContent.trim()) return true;
    }
    var wrap = n.closest('label');
    if (wrap && vis(wrap) && wrap.textContent.trim()) return true;
    var lb = (n.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean);
    for (var j = 0; j < lb.length; j++) {
      var t = document.getElementById(lb[j]);
      if (t && vis(t) && t.textContent.trim()) return true;
    }
    var field = n.closest('.field');
    if (field) {
      var fl = field.querySelector('label, .field-label');
      if (fl && vis(fl) && fl.textContent.trim()) return true;
    }
    if (n.getAttribute('aria-label') && (n.closest('td') || n.closest(TOOL_ROWS))) return true;
    return false;
  }

  /**
   * Find rows of controls whose height or top edge differ by more than 1 px.
   * @param {Element} scope - the visible view.
   * @returns {{rows: number, bad: string[]}} rows examined and one line per uneven group.
   */
  function unevenRows(scope) {
    var bad = [];
    var rows = visAll(scope, ROW_SEL).filter(function (row) { return !row.closest('.menu-list'); });
    var examined = 0;
    rows.forEach(function (row) {
      var items = visAll(row, ROW_ITEM_SEL).filter(function (n) {
        return !n.closest('.menu-list') && n.parentElement.closest(ROW_SEL) === row;
      });
      var boxes = items.map(function (n) { return { n: n, r: n.getBoundingClientRect() }; });
      var groups = [];
      boxes.forEach(function (b) {
        var g = groups.find(function (gg) {
          return gg.some(function (o) { return b.r.top < o.r.bottom - 4 && b.r.bottom > o.r.top + 4; });
        });
        if (g) g.push(b); else groups.push([b]);
      });
      groups.filter(function (g) { return g.length > 1; }).forEach(function (g) {
        examined++;
        var hs = g.map(function (b) { return Math.round(b.r.height); });
        var ts = g.map(function (b) { return Math.round(b.r.top); });
        if (Math.max.apply(null, hs) - Math.min.apply(null, hs) > 1 || Math.max.apply(null, ts) - Math.min.apply(null, ts) > 1) {
          bad.push(nameOf(row) + ': ' + g.map(function (b) {
            return nameOf(b.n) + ' h' + Math.round(b.r.height) + ' t' + Math.round(b.r.top);
          }).join(', '));
        }
      });
    });
    return { rows: examined, bad: bad };
  }

  /**
   * Measure row buttons per table: equal width in one column, and the row text on the button centre line.
   * @param {Element} scope - the visible view.
   * @returns {object} counts, widths per table, and findings.
   */
  function tableRows(scope) {
    var out = { tables: [], rowButtons: 0, rowsWithButtons: 0, widthBad: [], centreBad: [], centreMax: 0 };
    visAll(scope, 'table').forEach(function (t) {
      var cols = {};
      var btns = visAll(t, 'tbody td .row-actions > .btn:not(.btn-icon), tbody td.col-actions .btn:not(.btn-icon)');
      btns.forEach(function (b) {
        var td = b.closest('td');
        var key = td.cellIndex;
        (cols[key] = cols[key] || []).push(Math.round(b.getBoundingClientRect().width));
      });
      out.rowButtons += btns.length;
      Object.keys(cols).forEach(function (k) {
        var w = cols[k];
        var line = nameOf(t) + ' col ' + k + ': n' + w.length + ' w' + Math.min.apply(null, w) + '-' + Math.max.apply(null, w);
        out.tables.push(line);
        if (Math.max.apply(null, w) - Math.min.apply(null, w) > 1) out.widthBad.push(line);
      });
      visAll(t, 'tbody tr').forEach(function (tr) {
        var b = Array.prototype.slice.call(tr.querySelectorAll('td .row-actions > .btn, td.col-actions .btn')).filter(vis)[0];
        // An editable row (fields in its cells) lines up on the field boxes, not on a text centre line.
        if (!b || tr.querySelector('td input:not([type=checkbox]):not([type=radio]), td select, td textarea')) return;
        out.rowsWithButtons++;
        var br = b.getBoundingClientRect();
        var mid = (br.top + br.bottom) / 2;
        Array.prototype.slice.call(tr.children).forEach(function (td) {
          if (td === b.closest('td') || !vis(td) || !td.textContent.trim()) return;
          var rg = document.createRange();
          rg.selectNodeContents(td);
          var rr = rg.getBoundingClientRect();
          if (rr.height <= 0) return;
          var d = Math.abs((rr.top + rr.bottom) / 2 - mid);
          out.centreMax = Math.max(out.centreMax, Math.round(d * 10) / 10);
          if (d > 2) out.centreBad.push(nameOf(t) + ' row ' + tr.rowIndex + ' cell ' + td.cellIndex + ': ' + d.toFixed(1) + 'px off');
        });
      });
    });
    return out;
  }

  /**
   * Horizontal overflow of the page in whole px, also when overflow-x: clip on html or body hides the scroll bar.
   * An element inside a scroll region (overflow-x auto, scroll or hidden below body) does not count.
   * @returns {number} px past the right edge of the window (0 when nothing sticks out).
   */
  function pageOverflow() {
    var de = document.documentElement;
    var w = de.clientWidth;
    var worst = Math.max(de.scrollWidth - w, document.body.scrollWidth - w, 0);
    var all = document.body.querySelectorAll('*');
    for (var i = 0; i < all.length; i++) {
      var n = all[i];
      var r = n.getBoundingClientRect();
      if (r.right - w <= worst || r.width <= 0 || r.height <= 0) continue;
      var clipped = false;
      for (var a = n.parentElement; a && a !== document.body; a = a.parentElement) {
        if (/^(auto|scroll|hidden|clip)$/.test(getComputedStyle(a).overflowX)) { clipped = true; break; }
      }
      if (!clipped && getComputedStyle(n).visibility !== 'hidden') worst = r.right - w;
    }
    return Math.max(0, Math.round(worst));
  }

  // True when the element draws a visible border on any side or an outline.
  function hasEdge(n) {
    var cs = getComputedStyle(n);
    var sides = ['Top', 'Right', 'Bottom', 'Left'].some(function (s) {
      return parseFloat(cs['border' + s + 'Width']) > 0 && cs['border' + s + 'Style'] !== 'none';
    });
    return sides || (parseFloat(cs.outlineWidth) > 0 && cs.outlineStyle !== 'none');
  }

  /**
   * High Contrast (forced colors) shape checks: selected rows, switches and progress bars keep an edge.
   * @param {Element} scope - the visible view.
   * @returns {object} counts examined and findings.
   */
  function forcedShapes(scope) {
    var out = { selectedRows: 0, switches: 0, progress: 0, bad: [] };
    visAll(scope, 'tr.is-selected, tr[aria-selected="true"]').forEach(function (tr) {
      out.selectedRows++;
      var first = tr.querySelector('td, th');
      if (!hasEdge(tr) && !(first && parseFloat(getComputedStyle(first).borderLeftWidth) >= 2)) {
        out.bad.push('selected row without outline or border: ' + nameOf(tr) + ' row ' + tr.rowIndex);
      }
    });
    visAll(scope, '[role="switch"]').forEach(function (n) {
      out.switches++;
      if (!hasEdge(n)) out.bad.push('switch without border: ' + nameOf(n));
    });
    visAll(scope, '[role="progressbar"], .progress, .bar-track').forEach(function (n) {
      out.progress++;
      if (!hasEdge(n)) out.bad.push('progress bar without border: ' + nameOf(n));
    });
    return out;
  }

  /**
   * Measure the visible view of the page.
   * @param {object} opts - {forced: boolean} true in a forced-colors pass.
   * @returns {object} measurements and a list of findings for this screen.
   */
  function measure(opts) {
    var scope = document.querySelector('.view-section:not([hidden])') || document.getElementById('mainContent') || document.body;
    var out = { fails: [] };
    out.overflowPx = pageOverflow();
    if (out.overflowPx > 0) out.fails.push('horizontal overflow ' + out.overflowPx + 'px');
    var main = document.getElementById('mainContent') || document.body;
    var pri = visAll(main, '.btn-primary, .btn-pri').filter(function (b) { return !b.closest('.modal-backdrop'); });
    out.primaries = pri.length;
    if (pri.length > 1) out.fails.push(pri.length + ' visible primary buttons: ' + pri.map(nameOf).join(', '));
    var fields = visAll(scope, FIELD_SEL);
    out.inputs = fields.length;
    var unl = fields.filter(function (n) { return !hasVisibleLabel(n); });
    out.unlabeled = unl.length;
    if (unl.length) out.fails.push(unl.length + ' input(s) without a visible label: ' + unl.slice(0, 5).map(nameOf).join(', '));
    var ur = unevenRows(scope);
    out.controlRows = ur.rows;
    out.uneven = ur.bad.length;
    ur.bad.slice(0, 5).forEach(function (l) { out.fails.push('uneven row ' + l); });
    var tr = tableRows(scope);
    out.rowButtons = tr.rowButtons;
    out.rowsWithButtons = tr.rowsWithButtons;
    out.actionColumns = tr.tables;
    out.centreMaxPx = tr.centreMax;
    tr.widthBad.forEach(function (l) { out.fails.push('row buttons of unequal width ' + l); });
    tr.centreBad.slice(0, 5).forEach(function (l) { out.fails.push('row text not on the button centre line ' + l); });
    if (tr.centreBad.length > 5) out.fails.push('+' + (tr.centreBad.length - 5) + ' more rows off the centre line');
    var sizes = {};
    visAll(scope, '*').forEach(function (n) {
      var own = Array.prototype.some.call(n.childNodes, function (c) { return c.nodeType === 3 && c.textContent.trim(); });
      if (own || /^(INPUT|SELECT|BUTTON|TEXTAREA)$/.test(n.tagName)) sizes[getComputedStyle(n).fontSize] = 1;
    });
    out.fontSizes = Object.keys(sizes).sort(function (a, b) { return parseFloat(a) - parseFloat(b); });
    if (opts && opts.forced) {
      var fs = forcedShapes(scope);
      out.selectedRows = fs.selectedRows;
      out.switches = fs.switches;
      out.progressBars = fs.progress;
      fs.bad.forEach(function (l) { out.fails.push(l); });
    }
    return out;
  }

  global.__RHOPE_LAYOUT__ = { measure: measure, hasVisibleLabel: hasVisibleLabel };
})(window);
