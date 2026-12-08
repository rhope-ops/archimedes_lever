/* Test of the shared list tools in docs/templates/app-shell/shell-runtime.js, run by scripts/shell_lists_test.py.
 * A small fake page (no browser) runs the real runtime code: search, sort, pages, remembered view,
 * diagnostics scrubbing and the copy of the diagnostics text.
 * Network: none.
 * Writes: none.
 * Credentials: none.
 */
'use strict';
const fs = require('fs');
const vm = require('vm');

// ---- fake page --------------------------------------------------------------
const doc = {
  readyState: 'complete', body: {}, documentElement: {}, cookie: '',
  // Fake: no element has this id.
  getElementById() { return null; },
  // Fake: an event handler is not kept.
  addEventListener() {}
};
const copied = [];
const win = {
  document: doc, location: { protocol: 'file:', search: '' }, innerWidth: 1000, innerHeight: 800,
  // Fake: an event handler is not kept.
  addEventListener() {}, matchMedia: () => ({ matches: false }), __RHOPE_MANUAL_INIT__: true, close() {}
};
const sandbox = {
  window: win, document: doc, localStorage: { getItem: () => null, setItem() {} },
  navigator: { clipboard: { writeText: (t) => { copied.push(t); return Promise.resolve(); } } },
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
const cols = [{ key: 'name', label: 'Name' }, { key: 'n', label: 'Count' }, { key: 'x', label: 'Hidden', csv: false }];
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


// Copy the diagnostics text and finish.
S.copyDiagnostics().then((ok) => {
  check('diagnostics: copy writes the text to the clipboard', ok === true && copied.length === 1 && /^App: /.test(copied[0]));
  check('diagnostics: copied text holds none of the test messages', !/usaf|AREA52|jane|Jane|abc|Leave|Lists/.test(copied[0]));
  const src = fs.readFileSync(process.argv[2], 'utf8');
  check('air gap: no outside host in the runtime', !/https?:\/\/(?!127\.0\.0\.1)/.test(src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '')));
  finished = true;
  console.log(fails ? 'SHELL LISTS TEST FAIL: ' + fails : 'SHELL LISTS TEST PASS');
  process.exit(fails ? 1 : 0);
}).catch((e) => { console.log('FAIL exception ' + e.stack); process.exit(1); });
