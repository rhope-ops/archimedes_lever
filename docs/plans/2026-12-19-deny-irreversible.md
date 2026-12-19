# Plan: deny rules for 5 irreversible commands (2026-12-19)

Problem: the kit `.claude/settings.json` (synced to every app by `sync_merge._merge_deny`, which puts `check_blocks.DENY` first) does not deny `gh repo delete`, `gh release delete`, `rm -rf` (any flag order), `git branch -D` (and `--delete --force`) or `git push` to main/master. The Administrator approved these 5 (2026-12-19 ~06:15 CT). `gh pr merge` and `gh api .../merge` stay allowed. No rule is loosened.

Designs (simplest first):
- A. Only the literal examples (`rm -rf*`, `git branch -D*`, `git push origin main*`): about 12 rules. Misses `rm -fr`, `rm -r -f`, `git -C x push origin main`, `git push -u origin HEAD:main`; `git push origin main*` also blocks a branch `main-menu` (an existing corpus allow case).
- B. Claude Code glob rules (`*` = any text), one per flag form, in `check_blocks.DENY` and `.claude/settings.json`; cases in the shared corpus `scripts/guard_bypass_corpus.json` (guard `settings_deny`), run by `check_blocks.py --test` (already in `scripts/check.sh`). 46 rules.
- C. A PreToolUse hook that parses the command (like `scripts/worker_guard.py`). Strongest, but new code and not the approved form (deny rules).

Choice: B. It is the approved form; the matcher and the test harness exist; the sync carries DENY to apps with no new code.

Push (14): for B in main, master: `git *push * B`, `git *push * B *`, `git *push *:B`, `git *push *:B *`, `git *push *heads/B`, `git *push *heads/B *` (`heads/B` covers `refs/heads/B`); with a matched or every branch: `git *push*--all*`, `git *push * :`.
`rm` (16): `rm* -rf*`, `rm* -fr*`, `rm* -Rf*`, `rm* -fR*`, and each of `-r|-R|--recursive` with `-f|--force` in both orders in the `rm* -r* -f*` form (12), so a name or flag between them still matches.
`git branch` (12): `-D` (also covers `-Df`), `-df`, `-fd`, `-fD`, and `-d|--delete` with `-f|--force` in both orders (`git *branch* -d* -f*` form, so a branch name between the flags still matches).
`gh` (4): `gh repo delete*`, `gh release delete*`, `gh release -R* delete*`, `gh release --repo* delete*` (not `gh release * delete*`: it blocks notes with the word delete). `gh release delete-asset` is also blocked (it also deletes).

Decisions to document: `rm -r dir` (no force) and `rm -f file` stay allowed (not in the approval). `git branch -d` (safe delete) stays allowed. `git push origin main:claude/x` stays allowed (it writes claude/x).

What can go wrong:
- A kit script or hook runs `rm -rf` (e.g. the `scripts/kit` trap): deny rules match only the command text of a Claude tool call, not commands inside a script, so scripts and hooks are not affected. No kit skill or doc tells an agent to type these commands (grep of `.claude`, `docs`: 0 hits).
- Too broad: `git push -u origin claude/main-menu`, `git push origin claude/domain`, `git commit -m "push main menu fix"`, `rm -r build-frontend`, `rm -f report.txt`, `git branch -d old-feature` must stay allowed: corpus allow cases.
- Too narrow (known gaps, named in the PR): a bare `git push` or `git push origin HEAD` while on main (only GitHub branch protection holds it; the pre-push hook does not), quote tricks (`ma'in'`), abbreviated long options (`--rec --forc`, `--del --forc`), `/bin/rm -rf`, `command rm -rf`, `sudo rm -rf`, `xargs rm -rf`, `find -delete`, `rm -vrf`, `rm -rvf`, `rm -dfr`, `rm -fvr`, `gh api -X DELETE`.
- Known false positives: a commit message or release note that quotes a denied form (`git commit -m "block push to main"`). Fix: write it to a file, `git commit -F <file>` or `--notes-file` (the deliver skill step 1 already says this for other denied forms). Compound commands (`a && rm -rf x`): Claude Code checks each part; the kit matcher tests one command.
- Glob semantics differ from Claude Code: the rules use only `*`, as the existing DENY does; the Claude Code docs show the same `Bash(git * main)` form.

Review (2026-12-19, reviewer): REVISE, MAJOR 1 + MINOR 3; all folded in above. Code review (2026-12-19): 2 findings (rm flags apart; `gh release * delete*` too broad), both fixed; re-review: `-R` with no space, fixed.

Test: `python3 scripts/check_blocks.py --test` with new corpus cases (block: each bad form; allow: the forms above, `gh pr merge 5 --squash`, `gh api -X PUT repos/o/r/pulls/5/merge`, `git push origin claude/x`); `--settings` shows every rule in `.claude/settings.json`; `scripts/check.sh` last line CHECK PASS; sync_test still passes.
