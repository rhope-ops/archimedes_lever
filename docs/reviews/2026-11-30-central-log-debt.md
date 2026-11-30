# Fleet debt: central project log (2026-11-30)

Change: AGENTS.md "Project log" names the private central log `log/LOG.md` in rhope-ops/logs for every repo. Decision: docs/DECISIONS.md, 2026-11-30.

| Repo | Today | Fails or conflicts | Fix plan |
|---|---|---|---|
| archimedes_lever | docs/LOG.md (84 rows) | nothing; the file becomes a read-only archive with a pointer line | this pull request |
| anax | "Project log" project rule names a Claude doc (64 rows) | the project rule wins over the default until the sync | sync PR removes the project rule; a pointer line goes into the doc |
| ion | same (22 rows) | same | same |
| kanon | same (211 rows) | same | same |
| schima | docs/LOG.md (4 rows) in a public repo | nothing fails; the file becomes an archive | sync PR adds the pointer line |

All 398 rows are already in rhope-ops/logs `log/archive/` (logs PR #1, 3c97e3a).

debt-check: a98dab10dbe0
