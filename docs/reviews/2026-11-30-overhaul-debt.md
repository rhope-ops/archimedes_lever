# Fleet debt: overhaul step 2 (2026-11-30)

Changes: AGENTS.md "Delivery" (lane C split, `Review:` line) and "Rule text" (defaults and project rules by request); new kit caps `rules_file_tokens` 5,000 and `rules_total` 50 (warning 40); the session load only warns; new check `scripts/check_review_record.py` in the pull-request Action and check.sh; new workflow `.github/workflows/branch-cleanup.yml`. Plan: [2026-11-30-overhaul-plan.md](2026-11-30-overhaul-plan.md).

Measured on 2026-11-30 (`wc -c AGENTS.md`, bullets in "Hard rules" to "Commands" plus "Project rules", `python3 scripts/bloat_check.py --rules`), on each repo's origin/main:

| Repo | AGENTS.md tokens (cap 5,000) | Rule bullets (warn 40, cap 50) | Session load (warn only now) | Fails today | Fix plan |
|---|---|---|---|---|---|
| archimedes_lever | ~4,112 (+~110 with this change) | 31 | ~5,369 | nothing | none |
| anax | ~4,744 | 42 (WARN) | ~5,371 | nothing; WARN on bullets | step 5: merge or move project rules that a skill or doc already holds |
| ion | ~4,663 | 40 | ~5,390 | nothing | none |
| kanon | ~4,764 | 45 (WARN) | ~5,416 | nothing; WARN on bullets | step 5, as anax |
| schima | ~4,134 | 31 | ~5,033 | nothing | none |

After the kit sync each AGENTS.md grows by about 110 tokens: kanon ~4,874, still under 5,000.

Review record (public repos run the pull-request Action): an open pull request without a `Review:` line fails the separate "review-record" check (`.github/workflows/review-record.yml`) on its next push or text edit. A repo whose branch ruleset requires only "checks" does not block a merge on it; add "review-record" to the required checks where a ruleset exists. Open today: ion #168 and kanon #281 (Antigravity sessions). Fix: the session that owns each adds the line; GEMINI.md "Subagents and models" already asks for a fresh review.

Branch clean-up: the first run deletes, by the rule, the 11 branches the Administrator approved on 2026-11-30 (kit: 7 `claude/tr-*`, `claude/magical-faraday-o9phhz`; ion: `feat/batch-i2-clean`, `feat/batch-i2-validators-ang-securitytab`, `rhope-ops-patch-1`). It keeps the 5 `claude/token-usage` branches and the branches of open pull requests. A manual run is a dry run by default.

debt-check: a8eddb14a04c
