# Plan: a PATCH release for a CI or guard fix (DEC 2026-12-16 item 3)

Lane B (release pace rule and its guard). Default 7: this plan gets a fresh review before code.

## Problem
`scripts/release_guard.py --tag` refuses a tag less than 7 days after the last tag unless the fleet test record has
`"extra_release"`. A broken CI job or guard then waits up to a week, or needs the Administrator's own message.

## Designs (simplest first)
1. A new field in the fleet test record, for example `"ci_fix": true`. Simple, but the agent writes the claim itself; a
   schema change. Rejected: spoofable.
2. A marker in each change note (line 2 starts `CI fix:`). The agent writes it too. Rejected: spoofable.
3. The guard proves it from git: no new field. The tag is exempt from the 7-day pace only when all of these are true:
   - version = newest lower tag with the same MAJOR.MINOR and PATCH + 1 exactly;
   - the change notes of the release (each `docs/changes/*.md` other than README.md that a commit between that tag and the
     tagged commit added or changed; the release deleted them, so they are read from history) exist, and line 1 of each is
     exactly `PATCH`;
   - every file that differs between that tag and the tagged commit is a CI or guard path: `.github/`, `scripts/`,
     `tests/`, `docs/changes/`, `docs/releases/`, `docs/reviews/`, `docs/CHANGELOG.md`, `KIT_VERSION`, `toolchain.json`.
     A rule-text file (AGENTS.md, CLAUDE.md, `.claude/`, `.agents/rules/`, `docs/rules/`) is never a CI fix.

## Choice
Design 3. It reads only git; nothing new to write or trust. Any git error, no note, or a missing tag fails closed (the
pace rule then applies as today). The fleet test record stays required for every tag (`check_fleet_record` unchanged).
MINOR and MAJOR keep the 7-day pace.

## Risks
- `scripts/` is wide: a non-guard script fix can ride a PATCH release. Accepted: AGENTS.md hard rule 8 counts every
  script that check.sh or a hook runs as a guard file, and the fleet test still gates the tag.
- A note that a commit changed but did not delete (left on main): the release guard (non-tag mode) already refuses a
  release that leaves a note.

## Test (release_guard self-test, temporary repos)
PATCH+1 with a PATCH note and a scripts/ change, 2 days: pass. Same with a MINOR note: refused. PATCH+2: refused. Same
MAJOR.MINOR missing (1.1.0 after 1.0.0): refused. A change to AGENTS.md or `.claude/`: refused. No note in the range:
refused. A note whose line 1 is `PATCH fix` or blank: refused. 8 days: pass as today. The fleet record check still runs.
