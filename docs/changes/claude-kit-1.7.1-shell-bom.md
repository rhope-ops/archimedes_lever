PATCH
The app shell CSV export wrote a byte order mark as a literal character in `docs/templates/app-shell/shell-runtime.js`, so an app HTML and paste built from it failed the fleet guard FG-ASCII. It is now the escape `\uFEFF` (same output). `scripts/shell_lists_test.py` fails on any non-ASCII byte in a shell file.
A project that uses the shell must: run the sync, then rebuild its app HTML and pastes.
