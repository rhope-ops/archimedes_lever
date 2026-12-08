MINOR
App shell 1.7.0, part 3: column choice, view memory, CSV export and preview before a bulk change in `docs/templates/app-shell/shell-runtime.js`.
- The view (sort, columns, page size, page, filters with fixed options) is kept in the page's local storage under `rhope_view_<slug>_<list>_v1`. Search text and row data are never kept.
- CSV is built in the page and saved to the device. A text that starts with `=`, `+`, `-` or `@` gets a leading `'`.
- A bulk action shows "N items will change", the change and the item list, and waits for a confirm. Esc and Cancel change nothing (`RhopeShell.previewBulk`).
- Keyboard and screen reader: focus kept after a redraw, `aria-disabled` bulk buttons with a reason, Esc closes the column menu and dialogs.
A project that uses the shell must: run `scripts/sync_baseline.py` after the release, then rebuild its app HTML (`python3 scripts/build_app_html.py`). Old apps keep working with no change.
