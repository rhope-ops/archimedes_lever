MINOR
UI before/after: new `scripts/ui_shots.py` (headless Edge, Chrome or Chromium through Playwright on the dev machine; it aborts non-local page requests and blocks service workers, but not WebSocket or browser background traffic) and `docs/standards/ui-before-after.md` (synced). The PR template's "UI changes" table is required for an HTML app page change; the screenshots use invented data only.
A project must: sync the kit; install Playwright on the dev machine (`pip install playwright`) before its first UI change.
