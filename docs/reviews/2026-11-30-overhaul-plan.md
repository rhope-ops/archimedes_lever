# Overhaul plan: lane C, denylist, Antigravity parity, caps, branches

Approved by the Administrator on 2026-11-30 (~07:50 America/Chicago) in question dialogs: "Approve, cap: research numbers"; lane C "Split C, auto-merge most"; denylist "Private repo fetch"; scope "Antigravity pack, Review-record check, Role word fix"; branches "Wider rule + delete 11"; "Yes, claude/<topic>". After a restart or compaction, continue from the first open step without a new review.

Models and size: Opus lead and reviewers, Sonnet workers for the project syncs; about 10 agents; about 4-6 hours. The usage limit can interrupt a step.

## Steps

| # | Work | Lane | State |
|---|---|---|---|
| 0 | GEMINI.md points Antigravity at the pinned account preferences (kit #249, anax #235, ion #169, kanon #282, schima #20) | C | done 2026-11-30: all 5 merged (merge commits) and on origin/main |
| 1 | Cloud environment setup script: gitleaks, shellcheck-py, bandit, pylint (4 full-lane steps SKIP today in every repo) | environment approval | done 2026-11-30: saved to the "Work" environment; kit lane 31 -> 35 passed here; unproven until a fresh session |
| 2 | Kit rule texts, exact text in the pull request: lane C split (below); branch clean-up rule (below); review-record check (CI fails a pull request with no `Review:` line); caps (below); a `branch-cleanup.yml` workflow that applies the branch rule on GitHub | C | in progress: one pull request (this step) |
| 3 | Name list from a private repo: `check_content.py` fetches names and terms when the environment variable is missing, keeps them out of the workspace, fails closed; remove the two Antigravity special cases (16.0.3, 16.0.4) | C | open |
| 4 | Antigravity pack: `.agents/skills` link to `.claude/skills`; idempotent `scripts/ag_setup.sh` named in GEMINI.md; GEMINI.md kit-locked with a project part; a check that the pinned preference commit is the latest PREFERENCES.md change | C | open |
| 5 | Sync to anax, ion, kanon, schima; replace the 10 leftover "Maintainer" lines (hard rule "Role titles") | C, then auto under step 2 | open |

## Approved directions (exact texts come in the step 2 pull request)

- Lane C split: merge without asking when the Administrator asked for the change in their own message, checks are green, a fresh review found no MAJOR, and no guard is weakened. Still ask for hard-rule text, a weaker guard, a live, irreversible, data or security effect, an unfixed MAJOR, and another session's pull request. Each auto-merge gets a one-line notice with the diff link.
- Branch rule (approved text): "Delete a remote branch when its work is on main, its pull request is closed, or it has no pull request and no commit for 7 days; never a branch of an open pull request or `claude/token-usage`."
- Caps (research numbers): AGENTS.md cap 5,000 tokens (20,000 bytes); session load on unique text: warn 8,000, cap 12,000 tokens; rule bullets per AGENTS.md: warn 40, cap 50; the 5,500 per-repo load becomes a warning; the 200-line AGENTS.md cap stays. Sources: vendor guidance (Anthropic CLAUDE.md under 200 lines; Codex 32 KiB), IFScale arXiv 2507.11538, arXiv 2509.21051, a 2026 replication; the numbers are budget choices (confidence low), the direction is measured (confidence high).

## Host limits found (2026-11-30)

- Claude cloud sessions push only to the session branch: a delete or a new `claude/<topic>` branch gets HTTP 403 from the proxy, and the GitHub API ref delete is refused. The standing permission for `claude/<topic>` branches cannot take effect on this host; the 11 stale branches approved for deletion (kit: 7 `claude/tr-*`, `claude/magical-faraday-o9phhz`; ion: `feat/batch-i2-clean`, `feat/batch-i2-validators-ang-securitytab`, `rhope-ops-patch-1`) still exist. Step 2's workflow deletes them.
- Timing self-tests fail under parallel full lanes on a shared CPU (kanon build_site 1.09 s against 1 s); the same lane passes alone.

## Open question

- "Neon": the Administrator named it as an auditing agent; which product it is is not recorded yet.
