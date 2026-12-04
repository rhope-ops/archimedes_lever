# Fleet debt: proposals audit wave 1 (2026-12-04)

- Scope: the AGENTS.md default "Lean instructions" adds "(their fixed steps become scripts)"; the skills `rule-change`, `deliver` and `audit` get one line each (`docs/reviews/2026-12-04-proposals-sme-audit.md`, findings 1, 2 and 5).
- Measured: 2026-12-04 (America/Chicago 2026-12-03), with this branch's scripts. `grep -rn "procedures become skills\|steps a person repeats" scripts/ .github/` finds nothing, so no check reads the changed texts.

| Change | Fails today | Fix plan |
|---|---|---|
| AGENTS.md "Lean instructions" (wording only; no new rule bullet) | Nothing: no check reads the line; `python3 scripts/bloat_check.py --rules` gives RULES PASS (34 bullets, the same count as before) | Projects take the text at the next kit-update. |
| `rule-change` tier 2, `deliver` step 8, `audit` item 10 | Nothing: no check reads these lines. A fleet repo has no new duty until a delivery repeats a hand step; then it adds a Suggest item, which fails no check. | Projects take the skills at the next kit-update. |

debt-check: a7ccc1c2e8fe
