# Rule conflict check: rules-lanec (2026-12-05)

Branch `antigravity/rules-lanec` (rhope-ops/archimedes_lever). Reviewer: a fresh-context `research` subagent (Claude, Anthropic; exact tier not reported; the author is the same model family), started with only the changed lines (`python3 scripts/bloat_check.py --rules`), the whole AGENTS.md, docs/DECISIONS.md and the brief of `.claude/skills/rule-change/SKILL.md` "Conflict check".

## Changed lines

- Hard rule "Secrets and personal data": "on every push, and on every pull request in a public repo, in a repo that has the settings file `.check`" → "on every push and every pull request, in a repo that has the settings file `.check`".
- Hard rule "Guards and checks": "and, in a public repo, the pull-request Action, which reads `.check` from the base branch" → "and the pull-request Action, which reads `.check` from the base branch".
- Default "Start of session": "run `bash scripts/session_checkin.sh`" → "read the output of `scripts/session_checkin.sh` that the SessionStart hook printed (no hook output, as in Antigravity: run `bash scripts/session_checkin.sh`; …)".
- Default "Checks": "Merge-green = `scripts/check.sh` on head (+ PR CI in public repos)" → "Merge-green = the PR's \"checks\" Action on head; when the Action did not run, `scripts/check.sh` on head".

## Findings: 0 MAJOR, 5 MINOR

1. MINOR. Row 2026-11-18 of docs/DECISIONS.md approved the old Checks text and "in a public repo" in Secrets and Guards; the new row did not name it as replaced. Fixed: the Replaces cell of the new 2026-12-05 row names row 2026-11-18 (a decision row, not rule text).
2. MINOR. "Start of session": the kit-install clause now sits inside the "no hook output" branch, so with hook output in cached kit mode an agent can skip `scripts/check.sh --kit-install`. Suggested text: "…(no hook output, as in Antigravity: run `bash scripts/session_checkin.sh`); when it shows a kit script missing in cached kit mode, run `scripts/check.sh --kit-install` and then the check-in again; …". Not applied (MINOR findings do not change rule text again); in the PR for the Administrator.
3. MINOR. "Checks" lets a PR merge on the local full lane when the Action did not run, while the 2 hard rules say the PR content check runs on every pull request. Fix options: Checks adds "and report that the PR Action did not run", or the hard rules say "where the Action runs" (hard-rule text). Not applied; in the PR.
4. MINOR. "did not run" is unclear for a queued, cancelled or skipped Action. Suggested: "when the Action did not start or was skipped (not when it is queued, running, cancelled or failed)". Not applied; in the PR.
5. MINOR (reviewer addendum). Row 2026-11-18 says the SessionStart hook prints only a RESUMED line on resume or compact; the new "Start of session" text does not say what to do then. Fact: the new check-in hook matches `startup|resume`, so on a resume the check-in output is there; on a compact only the RESUMED line is. Suggested: "(no check-in output, as in Antigravity: run …; on a RESUMED line, do not run it again)". Not applied; in the PR.

No overlap is new; the new texts match "Delivery", "Batch delivery", "Fresh review", "Caps and audit" and rows 2026-12-02 and 2026-12-05.

## Fleet debt (T5)

The changes add no check and no stricter cap; the rule texts describe the kit 25.0.2 CI that the 5 fleet repos already call (`reusable-check.yml`), and the new SessionStart hook reaches each repo only by its kit-update. They fail nothing today in any fleet repo.

debt-check: 798603dfd11e

rule-conflict-check: 798603dfd11e
