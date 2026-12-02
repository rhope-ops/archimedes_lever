# Kit `v25.0.0` Rule Conflict Check (`2026-12-02`)

- **Scope:** Non-hard-rule token trim of `AGENTS.md` (`## Order of authority`, `## Defaults`, `## Commands`) for Kit `v25.0.0` (`DEC-6`, `M12`, `fleet-sme-merged-decisions.md` locked by the Administrator `2026-12-02`).
- **Hard rules (`## Hard rules`, L21–39):** **0 lines changed** (byte-identical to `origin/main`).
- **Session load:** `17,233` bytes (`~4,308` tokens, below `<4,500` target and `5,500` cap).
- **Method:** Short conflict-check record per `.claude/skills/rule-change/SKILL.md` ("When only defaults or project rules changed, the record can be short: the changed lines, the result of step 1 of Steps, and the hash line").

## Changed Rule Lines (`origin/main..HEAD`)

1. `The Administrator's current request (overrides defaults; hard rules change only by text edit).`
2. `This file: "Hard rules", then "Project rules", then "Defaults".`
3. `The Administrator's account preferences.`
4. `docs/NEXT_PROMPT.md (kit clone: docs/KIT_HANDOFF.md).`
5. `**Start of session.** Run \`python3 scripts/first_use_check.py\` and \`scripts/session_checkin.sh\`; report git status, read handoff, and check env docs before claiming a missing capability.`
6. `**Decisions.** Make routine choices; ask the Administrator (2–4 options, REC first) on content, authority or "The Administrator's approval", while continuing unblocked work. Treat speed/waste complaints as fixes to work, not rules/guards (speed-only check changes excepted). Log decisions in docs/DECISIONS.md; check it before altering approved choices.`
7. `**Assumptions.** Before 3+ step work, list key assumptions with source and confidence (high/medium/low); ask on low ones.`
8. `**Administrator changes.** The Administrator may change anything (guards/kit): state removed protection (relock kit files), then apply; only their message or brief counts.`
9. `**Delivery.** Commit, push, PR and merge by lane (\`.claude/skills/deliver/SKILL.md\`): Lane A (non-rule docs, green); Lane B (code/checks/speed-only check changes/requested non-hard rule or guard edits weakening nothing: green + 0 MAJOR fresh review); Lane C (hard rules, weaker guard, unrequested rule/guard, unapproved UI, unfixed MAJOR, self-review, or approval items: ask). Add \`Review:\` (\`scripts/check_review_record.py\`), verify origin/main, republish artifacts.`
10. `**Batch delivery.** Put multi-PR releases on one branch/PR with one final head check; start independent workers together; ask foreseeable questions upfront; review and check each pushed part immediately without waiting. Speed up work/checks at no cost or weaker coverage: if a check, build or round exceeds 5 min, fix its slowest step in-task and report before/after times.`
11. `**Checks.** \`scripts/git-hooks/pre-push\` runs fast lane on push (do not pre-run). Merge-green = \`scripts/check.sh\` on head (+ PR CI in public repos). Edit generated files via source.`
12. `**Fresh review.** Lanes B/C: fresh \`reviewer\` (else new session, tier >= author; small change: \`deliver\`) gets diff + brief only; else self-review (Lane C). Re-review fixes/conflicts; "only the number moved" is MAJOR.`
13. `**Skills.** Load matching skills in full + PROJECT.md before acting; UI/page/tool work also loads \`verify\`, \`pages-and-tools\`, \`ui-design\`. Hook blocks shell slices of SKILL.md.`
14. `**Reporting.** Report actual checks, counts, header-TZ times and links; end turns with preference summary (else status + Decide/Copy/Suggest per \`.claude/skills/rule-change/SKILL.md\`).`
15. `**Handoff.** Track status and save deliverables in repo immediately (\`.claude/skills/handoff/SKILL.md\`, docs/NEXT_PROMPT.md <= 40 lines). Save plans/reviews/refs to docs/plans/ or docs/reviews/ (or Drive outside DoD/NIPR repos), never scratchpad-only, and push plans before step 1.`
16. `**One home.** Keep one source of truth; link elsewhere. Reuse platform/OSS/existing code first (justify new builds in one line). Delete obsolete items in-commit; update README.md ("Purpose" first) on usage changes (\`scripts/bloat_check.py\`).`
17. `**Lean instructions.** One-line rules; hook-enforced rules become pointers, procedures become skills, new rules/caps cite defect + fleet debt.`
18. `**Caps and audit.** \`scripts/bloat_check.py\` enforces caps and baselines; check-in prints AUDIT DUE. Full audit on request; slow runs: \`.claude/skills/audit/SKILL.md\`.`
19. `**Project log.** Write story rows in-turn to docs/LOG.md (or "Project rules" target) yourself; never ask the Administrator to paste (\`.claude/skills/project-log/SKILL.md\`).`
20. `**Delegation.** Delegate substantial independent work (~30+ min, fresh review) with bounded disjoint files and done criteria; send broad searches/summaries to \`scout\`.`
21. `**Unattended work.** Away work needs a running owner before turn end; note usage-limit risk.`
22. `**Access.** Add needed deps only (report name, version, registry). Keep minimal credentials in host secret stores, never repo/workspace; leave account settings untouched.`
23. `**Kit files.** Kit owns this file outside "Commands"/"Project rules" and \`.check.lock\` files. Skill overrides: \`.claude/skills/<name>/PROJECT.md\`. Steps: \`.claude/skills/kit-update/SKILL.md\`.`
24. `Lint: \`scripts/check.sh\` (check 1b: ruff).`

## Step 1 Conflict Check (`AGENTS.md` & `docs/DECISIONS.md`)

- Searched all sections of `AGENTS.md` (header, Order of authority, Hard rules, Defaults, Commands, Project rules) and `docs/DECISIONS.md` (`v25.0.0` row and prior rows).
- **Result:** 0 conflicts, 0 contradictions with `## Hard rules` or `docs/DECISIONS.md`.
  - All 19 tightened `## Defaults` bullets preserve identical semantics, lane definitions, skill/script pointers, and `<!-- full -->` markers; no default weakens or contradicts any Hard rule.
  - `Lint: scripts/check.sh (check 1b: ruff).` matches the `v25.0.0` retirement of `pylint` (`DEC-6`, `M10`, `.pylintrc` removed, `toolchain.json` updated).

rule-conflict-check: 715e085cb655
