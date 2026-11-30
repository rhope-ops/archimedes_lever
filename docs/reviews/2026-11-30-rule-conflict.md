# Rule conflict check: overhaul step 2 (2026-11-30)

Changed rule lines (AGENTS.md, against origin/main): "Delivery" (lane C split; `Review:` line), "Rule text" (a hard rule is a line in "Hard rules" or a project rule marked "(cannot be changed)"; a default or project rule also changes on the Administrator's request with its text in full in the pull request), "One home" (existing tools first). Exact texts: the pull request and docs/DECISIONS.md rows of 2026-11-30.

Reviewer: the `reviewer` subagent on the author's tier (opus), fresh context, given the changed lines, the whole AGENTS.md and docs/DECISIONS.md and the brief of `.claude/skills/rule-change/SKILL.md`.

| Round | Findings | Outcome |
|---|---|---|
| 1 | 2 MAJOR: project rules marked "(cannot be changed)" looked open to lane B; the `Review:` line and the Action's event types gave circular orders. 5 MINOR: private-repo enforcement claim; lane B lacked the "text in full" condition; an unasked default-rule edit fit no lane; "security change" in two lanes; older exact-text rows not listed as replaced | All fixed in e53df2f |
| 2 | 0 MAJOR. MINOR: old exact-text lines in the rule-change and deliver skills and bloat_check; rule tests #22, #38 and the kit-update skill; the fast path covered rule and guard files; lane B lacked "widens no access" | The Administrator chose "Fix all a-f" (Engineering scope question, 2026-11-30); fixed |
| 3 (combined with code) | 1 MAJOR (code: a text edit could cancel and hide the checks run); MINOR: rule tests #20 and #22 title, one lane line | Fixed in 1f5363d; repeat review: 0 MAJOR |

Noted for the Administrator (not defects): "Engineering scope" ("no more") is a level-3 preference and AGENTS.md duties win over it; the approved "One home" text no longer names "check" or "doc section" and drops "replace".

rule-conflict-check: 35eb6ee3f8b1
