# Plan: a PATCH release for a CI or guard fix (DEC 2026-12-16 item 3)

Lane B (release pace rule and its guard). Default 7: this plan gets a fresh review before code. Rule freeze: the
coordinator's brief says the Administrator lifted it for DEC 2026-12-16 items 1-4; the merge confirms it.

## Problem
`scripts/release_guard.py --tag` refuses a tag less than 7 days after the last tag unless the fleet test record has
`"extra_release"`. A broken CI job or guard then waits up to a week, or needs the Administrator's own message.

## Designs (simplest first)
1. A new field in the fleet test record (`"ci_fix": true`). The agent writes the claim. Rejected: spoofable, schema change.
2. A marker in each change note. Rejected: spoofable.
3. The guard proves it from git alone. Chosen.

## Choice: design 3
Without `extra_release`, a tag inside the 7 days passes the pace check only when all of these are true; any git error
fails closed (the pace rule applies as today):
- Base = the highest version tag `vX.Y.Z` lower than the new version (by version, not by time). It is an ancestor of the
  tagged commit, and the new version is X.Y.(Z+1) exactly.
- Notes: every blob of `docs/changes/*.md` (not README.md) in the tree of any commit in base..tagged commit (merge
  commits included; the release deleted the notes, so they are read from history). At least one; line 1 of every blob,
  every version, is exactly `PATCH` (a note that was ever MINOR fails).
- Paths: `git diff --no-renames --name-only base tagged` (return code checked, non-empty) holds only CI, guard and
  release paths, an exact list: `.github/workflows/`, `scripts/git-hooks/`, `scripts/check.sh`,
  `scripts/check_sh_test.sh`, `scripts/check_content.py`, `scripts/check_content_scan.py`, `scripts/check_content_test.py`,
  `scripts/*_guard.py`, `scripts/*_guard_test.py`, `docs/changes/`, `docs/releases/`, `docs/reviews/`,
  `docs/CHANGELOG.md`, `KIT_VERSION`, `toolchain.json`. Any other path (rule text, skills, product scripts, `tests/`)
  refuses.
The fleet test record stays required for every tag (`check_fleet_record` unchanged). MINOR and MAJOR keep the pace.
Text: release.md step 1 and the release_guard docstring ("no exemptions").

## Risks
- A guard file outside the list (for example `scripts/log_check.py`, `scripts/check_instructions.py`) cannot ride a
  PATCH release: it waits, or uses `extra_release`. Accepted: narrow beats wide; the list can grow by an approved edit.

## Test (release_guard self-test, temporary repos)
Pass: PATCH+1, a PATCH note, a `scripts/x_guard.py` change, 2 days. Refused: a MINOR note; a note MINOR then edited to
PATCH; PATCH+2; 1.1.0 after 1.0.0; a change to AGENTS.md, `.claude/`, `tests/x.py` or `scripts/new_app.py`; a rename from `.claude/x` to `scripts/x_guard.py`; no note in the range; a note
whose line 1 is `PATCH fix`; base not an ancestor; a note added in a merge commit that is MINOR; a failed git diff (bad
ref). Highest-version base: tags v1.0.1 (older) and v1.0.0 (newer by time), new 1.0.2 passes. 8 days: pass as today.
