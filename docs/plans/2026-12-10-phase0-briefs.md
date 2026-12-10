# Phase 0 briefs: clear open work before the shell moves to Anax

Plan: `docs/plans/2026-12-10-unify-shell-in-anax.md`, Phase 0 (decision D6). One child session per repo, model sonnet. Each child reads its repo AGENTS.md first. The coordinator merges every PR; a child never merges.

Common rules for every brief:

- No design decisions: list candidates with trade-offs.
- A blocked command or a blocked check stops the task: report it; do not run it another way and do not change the text to pass.
- Read each skill you need in full with the Read tool, never by grep or sed.
- Update by merge, never rebase or force-push. Invented data only.
- Done = the repo full check (`scripts/check.sh`) passes on the head commit, or each remaining failure is shown to be the same on `main` with the log line; fresh `reviewer` passed; PR text has its `Review:` line.
- Report: PR link, head commit, check result lines, review result, model used.

## B1 · Ion · Finish PR #278 (opt-in sensitivity label check)

- Why: the Administrator chose "I finish it first" (2026-12-10). The engine helper it calls merged in Anax PR 337 on 2026-12-08.
- Branch: `claude/label-check-caller` (the PR's own branch). Base: `origin/main`.
- State on 2026-12-10 17:30 UTC: 76 commits behind main, merge conflicts, every check fails (checks ran on the old kit).
- Work: merge `origin/main` into the branch; resolve conflicts (generated paste files `paste/Ion.txt`, `paste/Ion-script.txt`, `paste/Ion.ps1.sha256.json` and `app/ion.html` are rebuilt with the repo build, never hand-merged); make the checks pass; confirm `tests/LabelCheck.Tests.ps1` passes.
- Allowed files: the 17 files the PR already changes, plus files the merge itself touches. A new file outside these: stop and report.
- Size: about 1,150 added lines, mostly generated paste. If the hand-written part is over 400 lines, report it; do not split it yourself.
- Hard rule 2 check: the label read stays on the selected site's list field only (no Graph, no tenant search). Any wider read: stop and report.

## B2 · Kanon · Follow-ups from the coordinator close-out (2026-12-10)

Do these in order, one PR each, in one child (one writer per repo):

1. Local checks that fail on `main`: run `scripts/check.sh`, list each failing step, and fix the cause. Done: 0 failing steps, or a named blocker.
2. PR #414 code-standard debt in the T29 r6 sign-in script: clear it with the repo code standard (`scripts/code_standard.py`). Do not adopt a new baseline to pass.
3. Three defects from the #418 review, each with a test that fails before the fix:
   - Save settings shows success after a failure.
   - Removing an office within 5 s updates the wrong office.
   - Side panels open on row 0.
   UI change: before and after screenshots (`scripts/ui_shots.py`, invented data).

## B3 · Anax · Window test driver

- Why: the coordinator close-out lists it as open; "a suggested task card is ready for it". Find that card in the Anax repo (`docs/NEXT_PROMPT.md`, `docs/plans/`, `docs/reviews/`). If there is no card, stop and report.
- Work: build what the card says, on branch `claude/window-test-driver`.
- Do not start an engine release, and do not change `VERSION` or the README engine line (plan decision D5: the next release is engine-v86, in Phase 2).
