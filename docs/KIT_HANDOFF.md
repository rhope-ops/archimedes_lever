# Kit handoff: archimedes_lever

Kit · Audit fixes · 2026-12-14 · #569

Updated: 2026-12-14 14:20 CST, by session "Kit · Audit fixes · 2026-12-14 · #569". Decisions: `docs/plans/2026-12-14-audit-decisions.md`; briefs and later decisions: `docs/plans/2026-12-14-audit-fixes-briefs.md`.

## Done (2026-12-14)

- Kit: #569 (items 4, 8: PowerShell telemetry opt-out; check.sh shows every FAIL line), #570 (item 7: AG SessionStart runs the first-use check and the skills copy), #571 (item 3, Lane B, the Administrator's yes at ad83398: one bandit run per local-checks job). Unreleased: change notes in `docs/changes/`.
- ion: #316 (item 5: regex warm-up), #317 (Run-Tests beside lint), #318 (Run-Tests in 2 groups), #314 (audit report). ion project checks 130 s to 69 s locally (median of 3).
- Item 2: `runner / local-checks` is required on anax, archon, ion, kanon, schima (the Administrator edited the rulesets; read back by API).

## Do not

- Touch nomos, poros or chrysos: frozen (the Administrator, 2026-12-14 about 14:15 CST: "I'll take care of them when they're ready"). Their sync PRs (nomos #56, poros #53, chrysos #51) are closed; branches `claude/kit-2-1-0-sync` kept.

## Next coordinator (audit items, Lane A unless named)

- 6: deny writes to kit guard paths in synced repos (orchestrator; fresh review).
- 9: anax `fetch_file` accepts a file whose SHA-256 matches (engine tag and relock).
- 13: anax lane speed (9 fixed 1 s waits in `tests/tools_unit.ps1`; prove their reason first).
- 14: kanon weekly scheduled ps51 and local-checks run on main (workflow, guard file).
- 15: delete superseded branches; turn the anax branch-cleanup workflow back on.
- 16: kanon T21 short PATH and kanon D4 import-error message (test-only PRs).
- 17: session check-in runs `scripts/check.sh --kit-install` when the `.check.lock` commit differs from the installed package (guard fix; fresh review).
- 11: kanon round e-mail Project rule exception: after the rule freeze (2026-12-24).
- Rounds: the `go.md` steps of archon, ion, kanon, schima still describe engine-v84; the apps run engine-v87. Update them (round skill) before a device round. The Administrator was asked; no answer yet.
- Gap: `POWERSHELL_UPDATECHECK=Off` is not set anywhere (a one-line tightening like item 4; not proposed yet).

## Needs the Administrator

1. Runner VM: add vCPUs when home (item 1, option B). Until then, jobs overlap (median 2.16x slower).
2. Attach rhope-ops/logs to the cloud environment (Repositories), so the project log row for the audit can be written; the row text is in the audit-fixes session report.
3. Frozen repos, when ready: they need the `RHOPE_READ_TOKEN` repo secret (ps51 fails without it after the engine relock) and `local-checks.yml` (the Administrator: after the VM upgrade).

## Older items (not checked on 2026-12-14)

- docs/reviews/2026-12-10-check-incident-map.md: the Incident column waits for the Administrator.
- No drift check between account and kit skill copies (REC: one line in check.sh).
