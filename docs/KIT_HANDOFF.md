# Kit handoff: archimedes_lever

Updated: 2026-12-03 — Kit `25.1.0` (`reusable-check.yml` sibling `check_content_*.py` copy + 25m `repo-checks` timeout, and USAF light mark preview).

## State

- Kit `25.1.0`: `.github/workflows/reusable-check.yml` copies non-conflicting sibling `scripts/check_content_*.py` helpers from the trusted base ref in `content-check` (preserving B2 secret isolation) and raises `repo-checks` `timeout-minutes` to `25`; `scripts/marks.py` adds `<mark>-usaf-light.svg` preview marks (PR #316), building on `25.0.2` private-repo PR CI and `RHOPE_READ_TOKEN`.

## Next

- Tag `v25.1.0`, then pin `anax` (`engine-v63`), `kanon`, `ion`, `schima`, and `archon` to Kit `v25.1.0` (`mode: "cached"`).
