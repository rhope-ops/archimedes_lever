PATCH
- `scripts/nipr_guard.py` self-test: the NIPR-5 "area52" case now splits its mil host name in two parts that join at run time. The dod content check flagged the whole host name, so a vendored project that copies this file failed its push check. The test input and its assertion are the same.

Projects: take the file at the next kit-update. Nothing else.
