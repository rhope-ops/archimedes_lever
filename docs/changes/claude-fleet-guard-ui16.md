PATCH
`scripts/check_app_ui.py` UI-16: an owner-locked `README.md` line. The HTML comment `<!-- locked: owner YYYY-MM-DD -->` alone on a line exempts only the next line from the README checks; a marker without a date does nothing (self-test cases for each). `docs/standards/app-ui-standard.md` section 9 documents it.
A project must: sync the kit; add the marker only above a line the owner decided to keep (for example ion #251 UI-16).
