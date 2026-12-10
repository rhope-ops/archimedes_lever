# handoff: fleet rules (override the account skill)

Fleet-specific rules taken out of the account `SKILL.md`, word for word where possible. Where they differ, this file wins.

## Intro and paths

- AGENTS.md "Save in repo" points here.
- The handoff file is docs/NEXT_PROMPT.md, within the AGENTS.md "Save in repo" cap (40 lines); the time zone is the one in the AGENTS.md header.
- The plan file itself goes where AGENTS.md "Save in repo" says (not docs/DECISIONS.md). A plan made from a source plan: `python3 scripts/log_check.py --coverage <file>` fails on an unmarked or "ask" row or a count mismatch (T7). In the account skill, "the user" means the Administrator. The heading is "Needs the Administrator" (`scripts/fleet_harvest.py` checks it): each open decision in one line, with its options and the recommendation. The Administrator approves the plan, and the in/out/later list before the plan.
- Where `.check` has the line `fleet: on`: also "Fleet format" below.
- Detailed evidence goes in the place AGENTS.md "Save in repo" names (`YYYY-MM-DD-<topic>.md`).
- Decisions: a decision by the Administrator is a row in docs/DECISIONS.md (date, scope, what it replaces). Public-safe fleet decisions live in lever docs/DECISIONS.md, private fleet decisions in rhope-ops/logs DECISIONS.md, and app-only decisions in the app. Full tier: a story event also gets a project log row (the `project-log` skill).
- Step 5: a handoff-only pull request is lane A.
- Step 6: resume-prompt example first line: `Anax · Build round R31`. Required here: add the session part of `python3 ~/.claude/hooks/token_log.py --summary` (in the kit: `scripts/token_log.py --summary`) to the resume prompt.
- In the kit clone itself (the KIT line at start), docs/NEXT_PROMPT.md is the template that projects get: do not fill it. The kit's own handoff file is docs/KIT_HANDOFF.md, with the same sections.
- Start from a handoff: read docs/NEXT_PROMPT.md as AGENTS.md "Act" says; after a restart or a compaction (the RESUMED line at start), run the check-in for the git state. The conflict rule is AGENTS.md "Order of authority".

## Fleet format

Only where `.check` has the line `fleet: on` (the Administrator, 2026-11-19). `scripts/check.sh` runs the format check (`scripts/fleet_harvest.py --check`).

- Under `Updated:`, the line `Next update: YYYY-MM-DD, <what it delivers>`.
- A section `## Timeline` after State, with lines `- YYYY-MM-DD · <milestone> · planned` (or `done`).
- Each "Needs the Administrator" line: `- D<n> · <question or action> · Options: <A> / <B> · REC: <option>` (an action: `Options: done / not done`).
- `D<n>` is the next free ID of docs/DECISIONS.md, whose rows start with an `ID` column (D1 = oldest, never reused; `python3 scripts/fleet_harvest.py --add-ids` adds the column once). The decided item keeps its ID in its DECISIONS.md row.
- Port and harvest steps: `docs/fleet.md` in the kit repo (`kit_url` in `kit.config.json`).

## Session names

- The Administrator finds sessions by project and task (the Administrator, 2026-11-19). The check-in prints the TITLE and SESSIONS lines.
- Step 1: the short name is the AGENTS.md `- Short name:` value (in the kit clone: `Kit`; the TITLE line prints the result); the date is in the header's time zone. Example: "Build round R30", "Title bar fix, engine v23".
- Step 2: example tag `project:kanon`.
- Step 3: example `Anax · Title bar fix · 2026-11-19 · #118`.
- Step 5: those that wait on the Administrator.
- Step 6: exception: a coordinator archives its predecessor as `.claude/skills/delegate/SKILL.md` "Child sessions" step 8 says. Archive only when the Administrator asks in their own message; "ready for the Administrator to review and archive" (the Administrator, 2026-11-20).
- Step 7: nothing waits on the Administrator; list each archived child in the turn summary (the Administrator, 2026-12-09). Steps: `.claude/skills/delegate/SKILL.md` "Child sessions".
