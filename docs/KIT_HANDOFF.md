# Kit handoff: archimedes_lever

The kit's own handoff (AGENTS.md "Handoff"; first use deletes it, and a project uses docs/NEXT_PROMPT.md). At most 40 lines, inside the session-load cap (`.check` counts it); evidence and older items: docs/reviews/. Times: America/Chicago.

Updated: 2026-11-29 10:10: kit 16.0.5 (`FLEET-MASTER-PLAN-v5.md`). Older items: [archive file](reviews/2026-11-24-kit-handoff-archive.md).

## State

- Kit 16.0.5: `nipr_guard.py:12` `milhost` hotfix for `profile: dod` repos, `check_instructions.py` developer-jargon lint + self-tests, and [2026-11-29 fleet audit](reviews/2026-11-29-fleet-audit.md) (`16.0.4`: AG private-repo `denylist: warn`).
- Fleet syncs (`FLEET-MASTER-PLAN-v5.md`): `anax` (was `rade`), `kanon`, `ion`, `schima`, `SPAR`, `36-3003.Z`, `65-601.Z`, `sofos-source`, `SEC` sync to `16.0.5`.

## Open

- Logo pass (approved 2026-11-30; [plan](reviews/2026-11-30-logo-pass-plan.md)): steps 1, 2 (tiles in 6 app repos, merged), 4 and 5 done; Anax engine-v56 released. Open: Drive writes (step 3) run by AG from the [dry run](reviews/2026-11-30-drive-brand-dry-run.md); Kanon and Schima lock moves to engine-v56; kit sync in icf-source and sofos-source (their check.sh fails on main).
- Skill-use re-audit due 2026-12-08; open items in [close-out list](reviews/2026-11-25-closeout-and-trim-proposals.md).

## Needs the Administrator

- Add the Dependabot secret `PII_GUARD_DENYLIST` if still missing on older Dependabot PRs.

## Do not

- Do not merge a kit pull request before listing open pull requests.
- Do not put a command that holds a denied git pattern in a shell heredoc: use the file tool.
- Do not loop on MINOR conflict findings: record them; only a MAJOR finding changes rule text again.
- Do not add kit text without measuring the session load of every repo first (`scripts/bloat_check.py --brief`): `kanon` is near the 5,500 cap.
