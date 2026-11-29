# Kit handoff: archimedes_lever

The kit's own handoff (AGENTS.md "Handoff"; first use deletes it, and a project uses docs/NEXT_PROMPT.md). At most 40 lines, inside the session-load cap (`.check` counts it); evidence and older items: docs/reviews/. Times: America/Chicago.

Updated: 2026-11-29 08:08: kit 16.0.3 (`FLEET-MASTER-PLAN-v5.md`). Older items: [archive file](reviews/2026-11-24-kit-handoff-archive.md).

## State

- Kit 16.0.3: Antigravity VM `pwsh` & `PII_GUARD_DENYLIST` session-start fixes (`first_use_check.py`, `check_content.py`, `session_checkin.sh`), `GEMINI.md` in `sync_baseline.py`, `bootstrap.sh` cleanup, DPI/AUMID P/Invoke rule (`16.0.2+`), and `workspace-shell.md` Side-Rail spec.
- Fleet syncs (`FLEET-MASTER-PLAN-v5.md` Wave 1): `rade`, `kanon`, `ion`, `schima`, `SPAR`, `36-3003.Z`, `65-601.Z`, and `SEC` sync `16.0.3` + `GEMINI.md`.

## Open

- Fleet audit scheduled in `FLEET-MASTER-PLAN-v5.md` Wave 1; skill-use re-audit due 2026-12-08.
- Open items in the [close-out list](reviews/2026-11-25-closeout-and-trim-proposals.md).

## Needs the Administrator

- Add the Dependabot secret `PII_GUARD_DENYLIST` if still missing on older Dependabot PRs.

## Do not

- Do not merge a kit pull request before listing open pull requests.
- Do not put a command that holds a denied git pattern in a shell heredoc: use the file tool.
- Do not loop on MINOR conflict findings: record them; only a MAJOR finding changes rule text again.
- Do not add kit text without measuring the session load of every repo first (`scripts/bloat_check.py --brief`): `kanon` is near the 5,500 cap.
