/* Test of the shared list tools in docs/templates/app-shell/shell-runtime.js, run by scripts/shell_lists_test.py.
 * A small fake page (no browser) runs the real runtime code: CSV, search, sort, pages, remembered view,
 * list states, preview-before-bulk-change, diagnostics and the Esc key.
 * Network: none.
 * Writes: none.
 * Credentials: none.
 */
'use strict';
const fs = require('fs');
const vm = require('vm');

// ---- fake page --------------------------------------------------------------
class Node_ {
  // Make a node with a tag.
  constructor(tag) { this.tag = tag; this.attrs = {}; this.kids = []; this.parentNode = null; this.handlers = {}; this._text = ''; this.hidden = false; this.value = ''; this.disabled = false; }
  // Set an attribute.
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === 'hidden') this.hidden = true; }
  // Read an attribute (null when absent).
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  // Remove an attribute.
  removeAttribute(k) { delete this.attrs[k]; }
  get id() { return this.attrs.id || ''; }
  set id(v) { this.attrs.id = v; }
  get className() { return this.attrs['class'] || ''; }
  set className(v) { this.attrs['class'] = v; }
  get classList() { return { toggle() {} }; }
  get style() { return this._style || (this._style = {}); }
  set textContent(v) { this.kids.forEach((k) => { k.parentNode = null; }); this.kids = []; this._text = String(v); }
  get textContent() { return this._text + this.kids.map((k) => k.textContent).join(''); }
  get nodeType() { return 1; }
  get checked() { return 'checked' in this.attrs; }
  set checked(v) { if (v) this.attrs.checked = ''; else delete this.attrs.checked; }
  get offsetParent() { return this.hidden ? null : {}; }
  // Add a child node.
  appendChild(k) { k.parentNode = this; this.kids.push(k); return k; }
  // Remove a child node.
  removeChild(k) { this.kids = this.kids.filter((x) => x !== k); k.parentNode = null; return k; }
  get firstChild() { return this.kids[0] || null; }
  // True when n is this node or below it.
  contains(n) { for (let x = n; x; x = x.parentNode) if (x === this) return true; return false; }
  // Store a handler for an event.
  addEventListener(ev, fn) { (this.handlers[ev] = this.handlers[ev] || []).push(fn); }
  // Run the handlers of an event.
  fire(ev, extra) { const e = Object.assign({ type: ev, target: this, key: '', preventDefault() {}, stopPropagation() {} }, extra); (this.handlers[ev] || []).forEach((f) => f(e)); }
  // Click: run handlers unless aria-disabled.
  click() { if (this.attrs['aria-disabled'] === 'true') return; this.fire('click'); if (this.onclick) this.onclick(); }
  // Give this node the focus.
  focus() { doc.activeElement = this; }
  // Fake text select.
  select() {}
  // Fake box.
  getBoundingClientRect() { return { left: 0, top: 0, bottom: 0 }; }
  // Fake: no ancestor match.
  closest() { return null; }
  // List every node below this one.
  all() { let out = []; this.kids.forEach((k) => { out.push(k); out = out.concat(k.all()); }); return out; }
  // True when the node fits a simple selector.
  matches(sel) {
    let m;
    if ((m = sel.match(/^\[([\w-]+)="([^"]*)"\]$/))) return this.attrs[m[1]] === m[2];
    if ((m = sel.match(/^\[([\w-]+)\]$/))) return m[1] in this.attrs;
    if ((m = sel.match(/^\.([\w-]+)$/))) return this.className.split(' ').indexOf(m[1]) !== -1;
    if ((m = sel.match(/^#([\w-]+)$/))) return this.id === m[1];
    return this.tag === sel;
  }
  // All nodes that fit the selector.
  querySelectorAll(sel) {
    const parts = sel.trim().split(/\s+/);
    let pool = [this];
    parts.forEach((p) => { const next = []; pool.forEach((n) => n.all().forEach((c) => { if (c.matches(p) && next.indexOf(c) === -1) next.push(c); })); pool = next; });
    return pool;
  }
  // First node that fits the selector.
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
}
const doc = new Node_('#document');
doc.body = doc.appendChild(new Node_('body'));
doc.readyState = 'complete';
doc.activeElement = null;
doc.createElement = (t) => new Node_(t);
doc.getElementById = (id) => { const f = doc.all().filter((n) => n.id === id); return f[0] || null; };
doc.cookie = '';
doc.documentElement = new Node_('html');
const store = {};
const copied = [];
const downloads = [];
const win = {
  document: doc, location: { protocol: 'file:', search: '' }, innerWidth: 1000, innerHeight: 800,
  // Store a handler for an event.
  addEventListener() {}, matchMedia: () => ({ matches: false }), __RHOPE_MANUAL_INIT__: true, close() {}
};
doc.addEventListener = Node_.prototype.addEventListener;
const sandbox = {
  window: win, document: doc, localStorage: { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } },
  navigator: { clipboard: { writeText: (t) => { copied.push(t); return Promise.resolve(); } } },
  Blob: class { constructor(parts) { this.text = parts.join(''); } },
  URL: { createObjectURL: (b) => { downloads.push(b.text); return 'blob:x'; }, revokeObjectURL() {} },
  setTimeout, clearTimeout, setInterval, clearInterval, Promise, console, URLSearchParams, JSON, Math, Object, Array, String, Number
};
sandbox.global = win;
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(process.argv[2], 'utf8'), sandbox);
const S = win.RhopeShell;
const T = S.tools;

// ---- tiny runner ------------------------------------------------------------
let fails = 0;
let finished = false;
process.on('exit', () => { if (!finished) { console.log('FAIL the test chain did not finish'); process.exitCode = 1; } });
// Print one result line and count a failure.
function check(label, ok) { console.log((ok ? 'ok   ' : 'FAIL ') + label); if (!ok) fails++; }
// Deep compare through JSON.
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);

// ---- pure helpers -----------------------------------------------------------
check('csv: plain text stays', T.csvCell('abc') === 'abc');
check('csv: comma and quote are quoted', T.csvCell('a,"b"') === '"a,""b"""');
['=1+1', '+1', '-1', '@SUM(A1)'].forEach((v) => check('csv: formula start ' + v + ' gets a leading quote', T.csvCell(v).charAt(0) === "'" && T.csvCell(v).indexOf(v) === 1));
check('csv: formula text with a comma is prefixed then quoted', T.csvCell('=a,b') === '"\'=a,b"');
check('csv: a number stays a number', T.csvCell(-5) === '-5' && T.csvCell(0) === '0');
check('csv: null is empty', T.csvCell(null) === '');
const cols = [{ key: 'name', label: 'Name' }, { key: 'n', label: 'Count' }, { key: 'x', label: 'Hidden', csv: false }];
check('csv: header, rows and CRLF', T.buildCsv(cols, [{ name: '=cmd', n: 2, x: 'z' }]) === 'Name,Count\r\n\'=cmd,2\r\n');
const rows = [{ id: 'a', name: 'Bravo', n: 10, st: 'open' }, { id: 'b', name: 'alpha', n: 9, st: 'done' }, { id: 'c', name: 'Charlie', n: 100, st: 'open' }];
check('filter: search is case blind', eq(T.filterRows(rows, cols, 'ALPHA', {}).map((r) => r.id), ['b']));
check('filter: value filter', eq(T.filterRows(rows, cols, '', { st: 'open' }).map((r) => r.id), ['a', 'c']));
check('sort: numbers sort as numbers', eq(T.sortRows(rows, cols[1], 'asc').map((r) => r.id), ['b', 'a', 'c']));
check('sort: desc and stable text', eq(T.sortRows(rows, cols[0], 'desc').map((r) => r.id), ['c', 'a', 'b']));
check('sort: input array is not changed', rows[0].id === 'a');
const pg = T.pageRows(rows, 9, 2);
check('page: page is held in range', pg.page === 2 && pg.pages === 2 && pg.from === 3 && pg.to === 3 && pg.rows.length === 1);
check('page: empty list', T.pageRows([], 1, 25).from === 0);
const setup = { columns: cols, filters: [{ key: 'st', label: 'Status', options: ['open', 'done'] }], pageSizes: [10, 25] };
const clean = T.sanitizeView({ sort: { key: 'evil', dir: 'asc' }, hidden: ['x', 'nope'], pageSize: 7, page: -4, filters: { st: 'bad' }, search: 'private', rows: [1] }, setup);
check('view: unknown values dropped', clean.sort === null && eq(clean.hidden, ['x']) && clean.pageSize === 0 && clean.page === 1 && eq(clean.filters, {}) && !('search' in clean));
check('view: all columns hidden resets', T.sanitizeView({ hidden: ['name', 'n', 'x'] }, setup).hidden.length === 0);
check('scrub: url, email, paths removed', T.scrubText('fail https://usaf.dps.mil/sites/x a.b@example.com C:\\Users\\me\\f.txt \\\\srv\\share\\f /home/me/f').match(/\[url\].*\[email\].*\[path\].*\[path\].*\[path\]/) !== null);
check('scrub: no raw url, email or drive letter left', !/https?:|@|C:|\/home/.test(T.scrubText('x https://h/p b@example.com C:\\a /home/me/f')));

// ---- diagnostics ------------------------------------------------------------
const mount = doc.body.appendChild(new Node_('div'));
mount.id = 'listMount';
const leaks = ['Cannot open usaf.dps.mil/sites/x/Lists/y', 'Access denied for AREA52\\jane.doe', "Not found: '/sites/abc/Lists/Leave'", 'User Jane Doe not found'];
leaks.forEach((m) => S.recordError(new Error(m)));
S.recordError(new TypeError('Could not read https://usaf.dps.mil/sites/<site> for a.b@example.com in C:\\Users\\x'), 'E_LIST-1');
const diag = S.buildDiagnostics();
check('diagnostics: app, shell, last error lines', /^App: App/.test(diag) && /\nShell: 1\.7\.0\n/.test(diag) && /\nLast error: TypeError E_LIST-1 at \d{4}-\d\d-\d\dT/.test(diag));
check('diagnostics: no url, email or path', !/https?:|@example|C:\\|usaf/.test(diag));
S.recordError(new Error('x'), 'bad code with spaces');
check('diagnostics: a code with free text is dropped', /\nLast error: Error at /.test(S.buildDiagnostics()));
leaks.forEach((m) => { S.recordError(new Error(m)); S.recordError(m); });
check('diagnostics: no free error text is kept', !/usaf|AREA52|jane|Jane|abc|Leave|Lists/.test(S.buildDiagnostics()));

// ---- list: states, view, bulk, export --------------------------------------
const ran = [];
const list = S.createList({
  id: 'main list', label: 'Test items', mount: 'listMount', rowKey: 'id', columns: cols, pageSizes: [2, 25],
  filters: [{ key: 'st', label: 'Status', options: ['open', 'done'] }],
  bulkActions: [{ id: 'close', label: 'Close items', change: 'Status becomes done.', run: (items) => { ran.push(items.map((r) => r.id)); return Promise.resolve(); } }],
  emptyText: 'Add the first item.', rowText: (r) => r.name, onRetry() {}
});
// Text of the list mount.
const text = () => mount.textContent;
check('state: loading first, role status and busy', /Loading items/.test(text()) && mount.querySelector('[aria-busy]') !== null);
list.setError('The list did not load.');
check('state: error has role alert and a retry button', mount.querySelector('[role="alert"]') !== null && /Try again/.test(text()));
list.setRows([]);
check('state: empty text', /No items yet/.test(text()) && /Add the first item/.test(text()));
list.setRows(rows);
check('list: table labelled, select-all plus 3 column headers with scope', mount.querySelector('table').getAttribute('aria-label') === 'Test items' && mount.querySelectorAll('th').length === 4 && mount.querySelectorAll('th').every((t) => t.getAttribute('scope') === 'col'));
check('list: row check boxes are labelled', mount.querySelectorAll('[data-row]').length === 3 && /^Select /.test(mount.querySelector('[data-row] input').getAttribute('aria-label')));
// Select-all box: stays checked after the page rebuilds, and a second click clears the page.
mount.querySelector('[data-select-all]').checked = true; mount.querySelector('[data-select-all]').fire('change', { target: mount.querySelector('[data-select-all]') });
check('list: select-all stays checked when every row of the page is selected', mount.querySelector('[data-select-all]').checked === true);
mount.querySelector('[data-select-all]').checked = false; mount.querySelector('[data-select-all]').fire('change', { target: mount.querySelector('[data-select-all]') });
check('list: select-all clears the page and shows unchecked', mount.querySelector('[data-select-all]').checked === false && mount.querySelectorAll('[data-row] input').every((i) => !i.checked));
const size = mount.querySelector('.list-size');
size.value = '2'; size.fire('change');
check('list: rows per page 2 shows 2 rows', mount.querySelectorAll('[data-row]').length === 2);
mount.querySelector('[data-sort="n"]').click();
check('list: sort sets aria-sort ascending', mount.querySelectorAll('th').filter((t) => t.getAttribute('aria-sort') === 'ascending').length === 1);
check('list: focus stays on the sort button', doc.activeElement && doc.activeElement.getAttribute('data-sort') === 'n');
const saved = JSON.parse(store['rhope_view_app_main_list_v1']);
check('view: stored under an app key with sort and page size only', saved.sort.key === 'n' && saved.pageSize === 2 && !('search' in saved));
check('list: pager status text', /Showing 1 to 2 of 3\. Page 1 of 2\./.test(text()));
check('list: pager status is a live status', mount.querySelector('.list-status').getAttribute('aria-live') === 'polite');
const search = mount.querySelector('.list-search');
search.value = 'secret-name'; search.fire('input');
check('view: search text is not stored', JSON.stringify(store).indexOf('secret-name') === -1);
check('list: no match state and clear button', /No items match/.test(text()));
mount.querySelectorAll('button').filter((b) => /Clear search/.test(b.textContent))[0].click();
search.value = ''; search.fire('input');
check('list: back to rows', /Showing 1 to 2 of 3/.test(text()));
const sel = mount.querySelector('[data-filter]');
sel.value = 'open'; sel.fire('change');
check('view: fixed-option filter stored', JSON.parse(store['rhope_view_app_main_list_v1']).filters.st === 'open');
check('list: filter narrows to 2', /Showing 1 to 2 of 2/.test(text()));
const mount2 = doc.body.appendChild(new Node_('div'));
mount2.id = 'listMount2';
const again = S.createList({ id: 'main list', label: 'Test items', mount: 'listMount2', rowKey: 'id', columns: cols, pageSizes: [2, 25], filters: [{ key: 'st', label: 'Status', options: ['open', 'done'] }] });
check('view: restored on next load', eq(again.getView().sort, { key: 'n', dir: 'asc' }) && again.getView().filters.st === 'open');
sel.value = ''; sel.fire('change');
const mount3 = doc.body.appendChild(new Node_('div'));
mount3.id = 'listMount3';
S.createList({ id: 'nums', label: 'Numbers', mount: 'listMount3', rowKey: 'id', columns: cols, pageSizes: [25], filters: [{ key: 'n', label: 'Count', options: [9, 10] }] }).setRows(rows);
mount3.querySelector('[data-filter]').value = '9'; mount3.querySelector('[data-filter]').fire('change');
check('list: a number option stays chosen in its filter', mount3.querySelector('[data-filter]').value === '9' && mount3.querySelectorAll('[data-row]').length === 1);
list.setRows(rows);

// cell render hook: a column may draw a chip or a row button; text stays text; a throwing renderer keeps the plain text
const mount4 = doc.body.appendChild(new Node_('div'));
mount4.id = 'listMount4';
let clicked = '';
const rcols = [{ key: 'name', label: 'Name', render: (v) => { const b = doc.createElement('button'); b.setAttribute('data-act', v); b.click = () => { clicked = v; }; return b; } },
  { key: 'st', label: 'Status', render: (v) => '<b>' + v + '</b>' }, { key: 'n', label: 'Count', render: () => { throw new Error('bad'); } }];
S.createList({ id: 'render', label: 'Render items', mount: 'listMount4', rowKey: 'id', columns: rcols, pageSizes: [25] }).setRows(rows);
check('render: an element is drawn in the cell', mount4.querySelectorAll('[data-act]').length === 3);
check('render: a text result is text, not HTML', !mount4.querySelector('b') && /<b>open<\/b>/.test(mount4.textContent));
check('render: a throwing renderer keeps the plain text', /Count/.test(mount4.textContent) && /100/.test(mount4.textContent));
check('render: CSV still uses the plain value', T.buildCsv(rcols, [rows[0]]) === 'Name,Status,Count\r\nBravo,open,10\r\n');

// bulk
const bulkBtn = () => doc.querySelector('[data-bulk="close"]');
check('bulk: button locked until a row is chosen', bulkBtn().getAttribute('aria-disabled') === 'true');
list.runBulk('close').then((r) => check('bulk: with nothing chosen nothing runs', r === false && ran.length === 0));
list.select('a', true); list.select('c', true);
const done = list.runBulk('close');
const modal = doc.getElementById('bulkPreviewModal');
check('bulk: preview names the count, the change and each item', /2 items will change\./.test(modal.textContent) && /Change: Status becomes done\./.test(modal.textContent) && /Bravo/.test(modal.textContent) && /Charlie/.test(modal.textContent));
check('bulk: dialog is modal, labelled, open', modal.getAttribute('aria-modal') === 'true' && modal.getAttribute('aria-labelledby') === 'bulkPreviewTitle' && !modal.hidden);
check('bulk: nothing ran before confirm, first focus is on Cancel', ran.length === 0 && doc.activeElement.id === 'btnBulkCancel');
// Esc path: the shell closes the top dialog with closeModal, which must read as Cancel.
win.RhopeShell.closeModal();
done.then((r) => {
  check('bulk: Esc (closeModal) cancels, nothing ran', r === false && ran.length === 0 && modal.hidden);
  list.setRows(rows);
  list.select('a', true);
  const second = list.runBulk('close');
  doc.getElementById('btnBulkConfirm').click();
  return second.then((ok) => { check('bulk: confirm runs the action once with the chosen rows and the list locks again', ok === true && eq(ran, [['a']]) && bulkBtn().getAttribute('aria-disabled') === 'true' && !mount.querySelector('[data-row] input').checked); });
}).then(() => {
  list.setRows(rows);
  list.select('a', true);
  const third = list.runBulk('close');
  doc.getElementById('btnBulkCancel').click();
  return third.then((r) => check('bulk: Cancel button cancels', r === false && ran.length === 1));
}).then(() => {
  // export
  downloads.length = 0;
  list.setRows([{ id: 'z', name: '=HYPERLINK("x")', n: 1, st: 'open' }]);
  list.exportCsv();
  check('export: CSV built in the page, formula guarded, hidden column left out', downloads.length === 1 && /'=HYPERLINK/.test(downloads[0]) && !/Hidden/.test(downloads[0]));
  return S.copyDiagnostics();
}).then((ok) => {
  check('diagnostics: copy writes the text to the clipboard', ok === true && copied.length === 1 && /^App: /.test(copied[0]));
  check('diagnostics: copied text holds none of the test messages', !/usaf|AREA52|jane|Jane|abc|Leave|Lists/.test(copied[0]));
  const src = fs.readFileSync(process.argv[2], 'utf8');
  // Comments go; a "//" inside a URL (https://host) stays, because only a "//" at a line start or after a space is a comment.
// Takes source text; gives it back without comments.
const noComments = (t) => t.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|\s)\/\/.*$/gm, '$1');
// Takes source text; says whether it names a host other than 127.0.0.1.
const outsideHost = (t) => /https?:\/\/(?!127\.0\.0\.1)/.test(noComments(t));
check('air gap: the check itself sees an outside host', outsideHost('fetch("https://example.com") // x') && !outsideHost('// https://example.com\nfetch("http://127.0.0.1/")'));
check('air gap: no outside host in the runtime', !outsideHost(src));
  finished = true;
  console.log(fails ? 'SHELL LISTS TEST FAIL: ' + fails : 'SHELL LISTS TEST PASS');
  process.exit(fails ? 1 : 0);
}).catch((e) => { console.log('FAIL exception ' + e.stack); process.exit(1); });
