PATCH
- `scripts/nipr_guard.py` self-test: the NIPR-5 "area52" case now uses an invented host (`org.area52.example`) in place of a real mil host name, which the dod content check flagged, so a vendored project that copies this file failed its push check. The case still checks that `.area52.` text is not flagged.

Projects: take the file at the next kit-update. Nothing else.
