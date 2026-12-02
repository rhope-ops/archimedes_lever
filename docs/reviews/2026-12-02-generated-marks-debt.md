# Generated marks check: fleet debt record

Rule T5 of the rule-change skill: before a new check, list what it would fail today in every fleet repo, with a fix plan. New check: scripts/check.sh step "generated marks" (`python3 scripts/marks.py --check`, both lanes). The Administrator asked for it on 2026-12-02 ("Fix maker + add the check (Recommended)").
Prevents: a generated mark that the maker would overwrite, for example the Delta ring going back to 90 arcs.

The step runs only when both `scripts/marks.py` and `docs/brand/marks/marks.json` exist. The sync copies neither of them, so the step runs only in the kit.

| Repo | Fails today | Fix plan |
|---|---|---|
| archimedes_lever (kit) | 0 (`MARKS CHECK PASS` on this branch, after the maker fix) | This change |
| kanon, anax, ion, schima (local clones, measured 2026-12-02) | 0: no `docs/brand/marks/marks.json` and no `scripts/marks.py`, so the step does not run | None |
| Other kit-synced repos | 0: the sync does not copy `docs/brand/marks/` | None |

debt-check: 67b6cf7d5147
