MINOR
App shell 1.7.0: shared list tools in `docs/templates/app-shell/shell-runtime.js` (`RhopeShell.createList`, `renderState`, `previewBulk`, `copyDiagnostics`).
- One list component with empty, loading and error states (`role` status and alert), search, filters, sort, column choice, pages and CSV export.
- CSV is built in the page and saved to the device. A text that starts with `=`, `+`, `-` or `@` gets a leading `'`.
- The view (sort, columns, page size, page, filters with fixed options) is kept in the page's local storage under `rhope_view_<slug>_<list>_v1`. Search text and row data are never kept.
- A bulk action shows "N items will change", the change and the item list, and waits for a confirm. Esc and Cancel change nothing.
- A Copy diagnostics button in Help copies the app name and version, the shell version and the last error. URLs, e-mail addresses and paths are removed.
- Keyboard and screen reader: labelled tables, `aria-sort`, live page status, `aria-disabled` bulk buttons with a reason, focus kept after a redraw, Esc closes the column menu and dialogs.
- New self-test `scripts/shell_lists_test.py` (needs Node.js) in `scripts/check.sh`.
A project that uses the shell must: run `scripts/sync_baseline.py` after the release, then rebuild its app HTML (`python3 scripts/build_app_html.py`). To use the list component, call `RhopeShell.createList({...})` in the app JS. Old apps keep working with no change.
