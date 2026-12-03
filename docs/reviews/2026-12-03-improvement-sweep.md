# Improvement sweep: the kit (archimedes_lever)

- Date: 2026-12-03
- Repo: rhope-ops/archimedes_lever (the kit)
- Head commit: 13a0532
- Mode: read-only report. No edits, commits or pushes. This file is the only write.
- Scope: code files from `git ls-files` (Python, shell, JSON settings). No art, audio or binaries were read. No node_modules, paste/ or vendored folders are tracked (0 matches).

## Skills

The skills ran as review passes. Their methods were applied inline in report mode. The Skill tool was not loaded for them, because several of them (simplify, fewer-permission-prompts, revise-claude-md) apply edits by design, and this sweep is read-only.

| # | Skill | Status | Reason / scope |
|---|---|---|---|
| 1 | claude-md-management:claude-md-improver | run | CLAUDE.md (imports AGENTS.md), AGENTS.md, GEMINI.md |
| 2 | claude-md-management:revise-claude-md | run | Session transcript user and assistant text skimmed for learnings |
| 3 | claude-code-setup:claude-automation-recommender | run | `.claude/settings.json` hooks, agents, skills |
| 4 | fewer-permission-prompts | run | All transcripts under the projects folder scanned (73 files); allow rules proposed only, no settings written |
| 5 | engineering:tech-debt | run | File sizes, test layout |
| 6 | security-review | run | Whole repo: hook matcher, guards, risky calls (`shell=True`, `eval`, `pickle`, `verify=False`: none found) |
| 7 | engineering:documentation | run | README.md, docs/check-config-schema.md, docs/code-standard.md |
| 8 | code-review | run | Top files by size and churn: bloat_check.py, token_log.py, code_standard.py, check_content_scan.py, sync_baseline.py, build_site.py, check_settings.py, log_check.py, check.sh, check_instructions.py; plus guards with churn: nipr_guard.py, readme_script_check.py, check_content.py hook path, check_review_record.py. Reviewed by targeted reading, not line by line |
| 9 | simplify | run | Same files; report only |
| 10 | pr-review-toolkit:pr-test-analyzer | run | Test file mapping per script, self-test cases |
| 11 | pr-review-toolkit:silent-failure-hunter | run | All broad `except` handlers in scripts/ |

## Findings

### MAJOR

**KIT-01** · security-review · `.claude/settings.json:72`
- Summary: The content-check PreToolUse matcher does not match the artifact MCP tools that publish content out: `mcp__claude-artifacts__publish_version`, `publish_files`, `edit_version`, `db_write`, `reply_comment` (tested with `re.fullmatch` against the matcher: all False). The `Workflow` tool, which sends prompt text to subagents, also does not match. The matcher still lists the older names `Artifact|ArtifactData|ArtifactComments`. The hard rule "Secrets and personal data" says the hook runs on the tool calls that send content out, so a publish through the artifact MCP server is not scanned.
- Fix: Add `mcp__claude-artifacts__(publish_version|publish_files|edit_version|db_write|db_str_replace|reply_comment|reply_shared_comment|upload_asset)` and `Workflow` to the matcher (Administrator request needed: guard file). Add the test in KIT-07.
- Owner: kit

**KIT-02** · security-review / code-review · `scripts/nipr_guard.py:115`
- Summary: `RE_IEX` needs whitespace or `(` after `iex`, so the common pipeline form at line end is not caught. Tested with `scan_text('a.ps1', ...)`: `$c | iex` gives no finding, `$c|iex` gives no finding, `$c | iex;` gives no finding. Only `iex $c` is caught. This is a gap in an IMMUTABLE hard-rule guard (invariant 5).
- Fix: Use `(?<![\w$-])iex(?![\w-])`. Add the three forms to the self-test cases (`_test_cases`, `scripts/nipr_guard.py:408`).
- Owner: kit

**KIT-03** · security-review / code-review · `scripts/nipr_guard.py:53-56`
- Summary: `RE_EXEC_BYPASS` matches only `-ExecutionPolicy`, `-Exec` and `-EP` followed by whitespace and a bare value. Tested, no finding for: `-ExecutionPolicy:Bypass`, `-ExecutionPolicy "Bypass"`, `-ex bypass`, `-exe Unrestricted`. PowerShell accepts the colon form, quoted values and any unique prefix of `-ExecutionPolicy`. Gap in invariant 1.
- Fix: Match `-(?:ep|ex(?:e(?:c(?:u(?:t(?:i(?:o(?:n(?:p(?:o(?:l(?:i(?:c(?:y)?)?)?)?)?)?)?)?)?)?)?)?)?)(?:\s+|:)['"]?(?:Bypass|Unrestricted)\b`, and the same quoted form after `Set-ExecutionPolicy`. Add self-test cases.
- Owner: kit

### MINOR

**KIT-04** · fewer-permission-prompts · `.claude/settings.json:13`, `AGENTS.md:45`
- Summary: AGENTS.md "Start of session" tells the agent to run `scripts/session_checkin.sh` and `python3 scripts/first_use_check.py`. The allow list has only `Bash(bash scripts/session_checkin.sh*)`, so the bare form and the first_use_check call ask for permission each session.
- Fix: Add `Bash(scripts/session_checkin.sh*)` and `Bash(python3 scripts/first_use_check.py*)`, or change AGENTS.md:45 to the allowed `bash scripts/session_checkin.sh` form.
- Owner: kit

**KIT-05** · fewer-permission-prompts · `.claude/settings.json:3-18`
- Summary: Transcript scan (73 files) shows repeated read-only calls that are not on the allow list: `grep -n`/`grep -nE` (26), `sed -n` (16), `ls` (15+), `cat -n` (9), `jq -r` (6), `git diff` with flags (6, partly allowed). Read-only MCP calls seen: `mcp__claude-code-remote__list_repos`, `get_session`.
- Fix (proposed, not written): `Bash(grep -n *)`, `Bash(grep -nE *)`, `Bash(sed -n *)`, `Bash(cat -n *)`, `Bash(ls *)`, `Bash(jq -r *)`, `mcp__claude-code-remote__list_repos`, `mcp__claude-code-remote__get_session`. Do not add `cat *` or `find *` (a redirect or `-exec`/`-delete` makes them write).
- Owner: kit

**KIT-06** · claude-md-improver · `AGENTS.md:8`, `AGENTS.md:55`
- Summary: In the kit, the header lines are template placeholders (`{{TIMEZONE}}` and others). "Reporting" requires "header-TZ times", but the kit header has no zone. GEMINI.md gives a fallback zone for this case; AGENTS.md does not, so a Claude session in the kit has no rule for which zone to use.
- Fix: Add one clause to "Reporting" (or "Order of authority" item 4): in the kit clone, the zone comes from docs/KIT_HANDOFF.md (or the GEMINI.md fallback).
- Owner: kit

**KIT-07** · pr-test-analyzer · `.claude/settings.json:72`
- Summary: No test checks that the content-hook matcher covers the outbound tool names. `scripts/check_blocks.py` checks the deny rules, and `scripts/drift_test.py:100-119` only checks the matcher merge. The old names in the matcher (KIT-01) passed because nothing tests coverage.
- Fix: Add a self-test with a list of outbound tool names (artifact MCP, Workflow, Gmail send, Docs, remote send) and assert `re.fullmatch(matcher, name)` for each.
- Owner: kit

**KIT-08** · silent-failure-hunter · `scripts/preview_guard.py:81`, `scripts/skill_slice_guard.py:124`, `.claude/settings.json` (hook commands with `[ -f "$f" ] || exit 0`)
- Summary: Both guards return 0 on any exception with no output, and the hook command exits 0 when the file is missing. A broken guard is indistinguishable from a pass. This is the documented design (fail open), but nothing reports the failure.
- Fix: Keep fail-open, but print one line on stderr (for example `preview guard: error <class>; allowed`) so a broken guard is visible.
- Owner: kit

**KIT-09** · documentation · `docs/check-config-schema.md:71-78`
- Summary: The code-standard key table has no row for `code-strict-gate` (read at `scripts/check_settings.py:272`, documented in its header at line 23). Row 77 says `code-c1-safety: strict` needs a project gate, but `docs/code-standard.md:45` and the code also accept `code-strict-gate: on`.
- Fix: Add the row (`on`/`off`, default `off`, `docs/code-standard.md` "The strict gate") and change row 77 to "needs a project gate or `code-strict-gate: on`".
- Owner: kit

**KIT-10** · documentation · `docs/check-config-schema.md:66-67`, `:71-78`
- Summary: The line references are stale. `check_settings.py:213` (`code_settings`) is now at line 247. `code_standard.py:465`, `:239`, `:299`, `:162`, `:237`, `:297` point to unrelated lines (a docstring end, a PowerShell template line, a loop).
- Fix: Cite function names (for example `check_settings.code_settings`) instead of line numbers, or add a check that the cited line holds the named symbol.
- Owner: kit

**KIT-11** · revise-claude-md / claude-automation-recommender · `GEMINI.md:5`
- Summary: GEMINI.md pins the account-skill copies to a commit (`a9a5aa5`). In this session the copies in `docs/account-skills/` changed and the pin had to be moved by hand in a separate commit (6c9f7eb). No script, check or skill step names this pin: grep finds `docs/account-skills` only in GEMINI.md, bootstrap.sh and its test. The next change to a copy can leave Antigravity reading old text.
- Fix: Add a step to `.claude/skills/deliver/SKILL.md` "Release" (or a check in `scripts/release_guard.py`) that fails when `docs/account-skills/` changed after the pinned commit and GEMINI.md was not repinned.
- Owner: kit

**KIT-12** · claude-md-improver · `AGENTS.md:45`
- Summary: "Start of session" tells the agent to run `python3 scripts/first_use_check.py`, but the SessionStart hook already runs it (`.claude/settings.json:128`). "Lean instructions" (same file) says hook-enforced rules become pointers. The text makes a Claude session run the check twice.
- Fix: "The SessionStart hook runs `first_use_check.py`; run `bash scripts/session_checkin.sh` ..." (GEMINI.md keeps its own explicit step, because Antigravity runs no hooks).
- Owner: kit

### NIT

**KIT-13** · claude-md-improver · `AGENTS.md` "Role titles" (the line after the `<!-- /dod -->` marker)
- Summary: The rule's exceptions name DoD regulations and SharePoint internal names, but the rule sits outside the `<!-- dod -->` block, so every non-DoD project loads the DoD examples.
- Fix: Keep the rule; move the DoD examples into the dod block, or shorten to "except in a direct quote or a live internal name".
- Owner: kit

## Leads (unverified)

- Tech debt: `scripts/bloat_check.py` (1672 lines), `scripts/token_log.py` (1515) and `scripts/code_standard.py` (1511) are above the documented default `code-max-file-lines` of 600 (`docs/check-config-schema.md:71`), yet `bloat_check.py --brief` reports "big files 0". It was not verified whether the code standard exempts kit scripts or reads a different cap.
- `scripts/nipr_guard.py:181-189`: `_is_test_file` exempts any `*.tests.ps1` file and anything under `tests/` from invariants 2-7. If such a file reaches a gov device, the exemption may be too wide. Not checked whether test files ship in a paste.
- `scripts/nipr_guard.py:133`: the reviewer-comment pattern accepts any comment with the words `console` or `benign`, so an unrelated comment may satisfy invariant 6.
- `scripts/check_review_record.py:22`: a `Review:` line inside an HTML comment block (`<!--` on the line above) counts as a record. Not tested against GitHub's PR template handling.
- Test coverage: `scripts/worker_guard.py`, `scripts/release_guard.py`, `scripts/readme_script_check.py` (highest recent churn, 5 commits) and `scripts/check_review_record.py` have no `_test.py` file; each has a `--test` self-test run by `scripts/check.sh:214-260`. Self-test depth was not measured.
- Simplify: the long single-line hook matcher (`.claude/settings.json:72`) and the long SessionStart command (`.claude/settings.json` startup entry) are hard to review; moving them to a script with a list would make KIT-01 style gaps easier to see.

## Count

MAJOR 3 · MINOR 9 · NIT 1
