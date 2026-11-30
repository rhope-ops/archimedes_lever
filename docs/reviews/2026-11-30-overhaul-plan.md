# Overhaul plan: lane C, denylist, Antigravity parity, caps, branches

Approved by the Administrator on 2026-11-30 (~07:50 America/Chicago) in question dialogs: "Approve, cap: research numbers"; lane C "Split C, auto-merge most"; denylist "Private repo fetch"; scope "Antigravity pack, Review-record check, Role word fix"; branches "Wider rule + delete 11"; "Yes, claude/<topic>". After a restart or compaction, continue from the first open step without a new review.

Models and size: Opus lead and reviewers, Sonnet workers for the project syncs; about 10 agents; about 4-6 hours. The usage limit can interrupt a step.

## Steps

| # | Work | Lane | State |
|---|---|---|---|
| 0 | GEMINI.md points Antigravity at the pinned account preferences (kit #249, anax #235, ion #169, kanon #282, schima #20) | C | done 2026-11-30: all 5 merged (merge commits) and on origin/main |
| 1 | Cloud environment setup script: gitleaks, shellcheck-py, bandit, pylint (4 full-lane steps SKIP today in every repo) | environment approval | done 2026-11-30: saved to the "Work" environment; kit lane 31 -> 35 passed here; unproven until a fresh session |
| 2 | Kit rule texts, exact text in the pull request: lane C split (below); branch clean-up rule (below); review-record check (CI fails a pull request with no `Review:` line); caps (below); a `branch-cleanup.yml` workflow that applies the branch rule on GitHub | C | done 2026-11-30: kit #251 (lane C split, review record, branch clean-up, caps, Engineering scope) and #253 (two fixes found in the syncs) |
| 3 | Name list from a private repo: `check_content.py` fetches names and terms when the environment variable is missing, keeps them out of the workspace, fails closed; remove the two Antigravity special cases (16.0.3, 16.0.4) | C | done 2026-11-30, changed by the Administrator: no file in any repo; Antigravity copies the agents' Drive copy to ~/.config/pii-guard/denylist.txt; the 2 exceptions removed (kit #255; anax #237, kanon #285, schima #22) |
| 4 | Antigravity pack: `.agents/skills` link to `.claude/skills`; idempotent `scripts/ag_setup.sh` named in GEMINI.md; GEMINI.md kit-locked with a project part; a check that the pinned preference commit is the latest PREFERENCES.md change | C | done 2026-11-30: kit #255 and #256 (ag_setup.sh, locked GEMINI.md, pin check); synced to anax, kanon, schima |
| 5 | Sync to anax, ion, kanon, schima; replace the 10 leftover "Maintainer" lines (hard rule "Role titles") | C, then auto under step 2 | done 2026-11-30 for schima #21, anax #236, kanon #283 (kit ef7e8dc); ion held by the Administrator (its own tests fail as root, also on main; local commit 5822c9c, not pushed) |

## Approved directions (exact texts come in the step 2 pull request)

- Lane C split: merge without asking when the Administrator asked for the change in their own message, checks are green, a fresh review found no MAJOR, and no guard is weakened. Still ask for hard-rule text, a weaker guard, a live, irreversible, data or security effect, an unfixed MAJOR, and another session's pull request. Each auto-merge gets a one-line notice with the diff link.
- Branch rule (approved text): "Delete a remote branch when its work is on main, its pull request is closed, or it has no pull request and no commit for 7 days; never a branch of an open pull request or `claude/token-usage`."
- Caps (research numbers): AGENTS.md cap 5,000 tokens (20,000 bytes); session load on unique text: warn 8,000, cap 12,000 tokens; rule bullets per AGENTS.md: warn 40, cap 50; the 5,500 per-repo load becomes a warning; the 200-line AGENTS.md cap stays. Sources: vendor guidance (Anthropic CLAUDE.md under 200 lines; Codex 32 KiB), IFScale arXiv 2507.11538, arXiv 2509.21051, a 2026 replication; the numbers are budget choices (confidence low), the direction is measured (confidence high).

## Host limits found (2026-11-30)

- Claude cloud sessions push only to the session branch: a delete or a new `claude/<topic>` branch gets HTTP 403 from the proxy, and the GitHub API ref delete is refused. The standing permission for `claude/<topic>` branches cannot take effect on this host; the 11 stale branches approved for deletion (kit: 7 `claude/tr-*`, `claude/magical-faraday-o9phhz`; ion: `feat/batch-i2-clean`, `feat/batch-i2-validators-ang-securitytab`, `rhope-ops-patch-1`) still exist. Step 2's workflow deletes them.
- Timing self-tests fail under parallel full lanes on a shared CPU (kanon build_site 1.09 s against 1 s); the same lane passes alone.

## Open question

- "Neon": the Administrator named it as an auditing agent; which product it is is not recorded yet.

## Added during the run (the Administrator, 2026-11-30)

- Central project log: private rhope-ops/logs (renamed from token-logs), `log/LOG.md`; 398 earlier rows archived (logs #1-#3); kit #252 (generic default; fleet repos name the central log in Project rules; pull requests for every host).
- Preferences: "Engineering scope" and "existing tools first" (kit #251); the account text needs the Administrator's paste.

## Follow-ups (MINOR, not started)

- Token log: the hook installs from the newest kit release tag, which still names rhope-ops/token-logs; rows since 2026-11-26 sit on each repo's claude/token-usage branch. Needs a kit release tag (the Administrator), then a one-time merge into rhope-ops/logs.
- GEMINI.md: name the agents' Drive file exactly (the Administrator gives the name).
- ag_setup.sh: pip hash pins; dead gh mocks in 2 content and first-use tests; bootstrap owner_files lists GEMINI.md.

- ion: 2 tests fail when run as root (also on main); the sync waits for them.
- kanon: "PFM" as the deciding role in .claude/skills/deliver/PROJECT.md (hard rule "Role titles").
- anax: "Maintainer" in `.check` lines 12-13 (a guard file).
- GEMINI.md "Token logging" names scripts/token_log.py, which only the kit has.
- Timeline page: per-project filter for a central log (row_project).
