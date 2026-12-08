# PATCH: guard restore, text fixes, base64 check (Administrator approval 2026-12-08 18:41 CT)

- `.claude/settings.json`: the instruction check and skill-slice PreToolUse hooks are back (dropped in the 1.7.0 sync).
- Text only: `release.yml` comment (a failure warns), deliver skill (tag the record commit), app-ui skill (two-line identity).
- New check UI-17: no base64 data-URI payload over 20 KB in app HTML.
