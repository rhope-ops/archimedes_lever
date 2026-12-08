MINOR
App shell 1.7.0, part 1: Copy diagnostics and list helpers in `docs/templates/app-shell/shell-runtime.js` (`RhopeShell.copyDiagnostics`, `RhopeShell.tools`).
- A Copy diagnostics button in Help copies the app name and version, the shell version, and the type, short code and time of the last error. The error message is never copied.
- Plain status words: "Connected" and "Not connected. Start the app again from its desktop shortcut."; the close dialogs no longer name the WebBridge.
- Pure helpers for search, sort, pages and the remembered view (used by the list component in the next parts).
- New self-test `scripts/shell_lists_test.py` (needs Node.js).
A project that uses the shell must: run `scripts/sync_baseline.py` after the release, then rebuild its app HTML (`python3 scripts/build_app_html.py`). Old apps keep working with no change.
