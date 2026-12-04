# Fleet debt: fewer decision stops (2026-12-04)

- Scope: AGENTS.md defaults "Decisions", "Fresh review", "Lean instructions"; deliver step 5 `Friction:` line.
- Measured: 2026-12-03 (America/Chicago) with this branch's scripts: `grep -rn "Friction\|with/without\|reversible choices" scripts/ .github/` finds nothing, so no check reads the changed texts. `python3 scripts/bloat_check.py --rules`: 34 rule bullets, the same count as before.

| Change | Fails today | Fix plan |
|---|---|---|
| AGENTS.md "Decisions", "Fresh review", "Lean instructions" (wording; no new bullet) | Nothing: no check reads these lines | Projects take the text at the next kit-update. |
| deliver step 5 `Friction:` line | Nothing: `scripts/check_review_record.py` reads only `Review:` | Projects take the skill at the next kit-update. |

debt-check: 178d5c8ae22d
