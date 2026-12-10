PATCH
`scripts/anax_stub.py` and `scripts/schima_stub.py` now download locked files from the GitHub Contents API (api.github.com, `Accept: application/vnd.github.raw`) instead of raw.githubusercontent.com. Fine-grained tokens get HTTP 404 from the raw host for private repos (measured 2026-12-10: same token, raw 404, Contents API 200). The SHA-256 check is the same. This removes the "HTTP Error 404" failures in local-checks and the "flow packages stale" findings.
Projects: sync the kit. Nothing else to do.
