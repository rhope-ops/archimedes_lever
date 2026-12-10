PATCH
`reusable-local-checks.yml`: pip uses one cache per runner (`PIP_CACHE_DIR` in the runner's tool cache) instead of the cache in the service account's profile, which all runners on one computer shared. Several repo runners built the same kit wheel at the same time, and one failed in the Kit package step with "[WinError 5] Access is denied" (ion, 2026-12-10).
Projects: pin the caller workflows to the release that has this change. Nothing else to do.
