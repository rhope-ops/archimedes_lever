MINOR
App shell 1.7.0, part 2: shared list component in `docs/templates/app-shell/shell-runtime.js` (`RhopeShell.createList`, `RhopeShell.renderState`).
- One list component with empty, loading and error states (`role` status and alert), search, filters, sort and pages.
- Keyboard and screen reader: labelled tables, `aria-sort`, live page status.
A project that uses the shell must: run `scripts/sync_baseline.py` after the release, then rebuild its app HTML (`python3 scripts/build_app_html.py`). To use the list component, call `RhopeShell.createList({...})` in the app JS. Old apps keep working with no change.
