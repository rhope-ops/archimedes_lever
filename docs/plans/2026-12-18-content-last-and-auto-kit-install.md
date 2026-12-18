# Plan: ps51 content check does not skip the PS 5.1 tests; check.sh installs a missing kit package once

Problem (the Administrator's choice, 2026-12-18, via the coordinator; for kit v2.2.0, #621):
(A) In `reusable-ps51.yml` a content finding stops the job before the Defender scan, PSScriptAnalyzer, the NIPR-FIPS proof and the PS 5.1 unit and WebBridge tests, so one push shows only one class of failure.
(B) On a fresh clone of an app in cached mode (`.check.lock` `"mode": "cached"`), `scripts/check.sh` FAILs "kit package" (and "python lint") until a person runs `scripts/check.sh --kit-install`.
Done = both behaviours shown by a test, full `scripts/check.sh` PASS, fresh review, CI green on #621, fleet test PASS on 5 apps.

## (A) designs
1. `continue-on-error: true` and `id: content` on the content step; a last step "Fail the job when the content check failed" with `if: ${{ !cancelled() && steps.content.outcome == 'failure' }}` that exits 1. Simplest.
2. Move the content step to the end. Then a failed test step skips it (default `success()`): a content finding is hidden; refused.
Choice: 1. The gate runs on docs-only and draft runs too (it reads no docs or draft flag). Review fix: the one step that runs repo code with a token ("Fill the Anax engine cache") also needs `steps.content.outcome != 'failure'`, as before. Test: `scripts/docs_only_ci_test.py` asserts the content step has `continue-on-error: true` and `id: content`, and the gate step exists, reads `steps.content.outcome == 'failure'` and `!cancelled()`, and is after every other step.

## (B) designs
1. Before the steps, in a full run without `--cached` (never the Stop guard's fast lane), when `pkg_mode`, not `--kit-install`, no failed-try stamp for this lock commit in `.git/kit-auto-install-failed`, `CHECK_NO_AUTO_KIT` unset, not in CI (`GITHUB_ACTIONS` unset: CI runs `--kit-install` as its own step), and every untracked `scripts/` file the lock lists is missing (a fresh clone; found by inline Python: the lock's `scripts/` keys less `git ls-files`, the logic of `kit_package.package_files`, because the package is not there yet): print one line `KIT PACKAGE: not installed (fresh clone): running scripts/check.sh --kit-install once` and run it. Then the normal steps run; "kit package" still verifies. If the install fails, print its output and go on: "kit package" FAILs as before.
2. Always run `--kit-install` when `kit --verify` fails. Refused: `kit --install` overwrites an edited copy, so a changed kit file would be hidden.
Choice: 1. A present file (edited or not) keeps today's FAIL; nothing is overwritten. No condition on the per-SHA cache (review: a fresh clone on a machine with the package cached is a fresh clone too; `--kit-install` then skips pip).
Never from `--hook`, `--status`, `--content` (they exit before this point) and never twice (one call, no loop; the child call is `--kit-install`, which exits).

## Risks
- (A) a later step that fails still fails the job; the gate only adds a failure. Weakens no guard: the job is red on a content finding as before.
- (B) a network call (pip from the kit URL in `.check.lock`, the same command `--kit-install` runs today) that now starts without a typed command. Only the fixed kit URL from the lock; no new host. Lane B (guard file; a new automatic install).
- (B) offline: one try per lock commit (review fix: a failed try writes the stamp); on failure the FAIL line is the same as today. The pre-push hook (full lane) can now start this pip call too.
- Rule freeze (26-12-10 to 26-12-24): exception by the Administrator's choice of these 2 fixes for kit 2.2.0 (2026-12-18, relayed by the coordinator); DECISIONS row.

## Test
- (A) `docs_only_ci_test.py` cases above; CI run of #621 green.
- (B) `scripts/check_sh_test.sh` exports `CHECK_NO_AUTO_KIT=1` for every inner run (no pip call from the self-test); the new cases unset it: a temp repo in cached mode with a fake `archimedes_kit` source (`ARCHIMEDES_KIT_CACHE` and a stub `--kit-install` path via a local `kit_url` file:// repo): fresh clone prints the one line and passes "kit package"; an edited untracked copy present: no auto-install, "kit package" FAILs; `CHECK_NO_AUTO_KIT=1`: no auto-install.
- Fleet test v2.1.0 -> new head, 5 apps.
