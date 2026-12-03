# Fleet improvement sweep: summary

Date: 2026-12-03 (America/Chicago). Plan: `docs/reviews/2026-12-03-fleet-improvement-sweep-plan.md` (approved by the Administrator, 2026-12-03).
Source: 13 phase-1 reports, one per repo, at `docs/reviews/2026-12-03-improvement-sweep.md` in each repo (read-only pass, 11 skills, Opus agents). Counts below are computed by script from the agents' structured results; each agent's counts equal its findings list.

## Findings per repo (ordered by MAJOR)

| Repo | MAJOR | MINOR | NIT | Owner project | Owner kit |
|---|---|---|---|---|---|
| 36-3003.z | 5 | 11 | 4 | 11 | 9 |
| schima | 4 | 11 | 2 | 15 | 2 |
| archimedes_lever | 3 | 9 | 1 | 0 | 13 |
| kanon | 2 | 9 | 1 | 10 | 2 |
| 65-601.z | 2 | 8 | 3 | 12 | 1 |
| anax | 2 | 6 | 2 | 8 | 2 |
| archon | 1 | 18 | 3 | 22 | 0 |
| no-more-beyond | 1 | 13 | 3 | 17 | 0 |
| transcription_assistant | 1 | 9 | 5 | 15 | 0 |
| logs | 1 | 5 | 1 | 7 | 0 |
| ion | 0 | 8 | 2 | 9 | 1 |
| spar | 0 | 8 | 2 | 8 | 2 |
| sofos-source | 0 | 5 | 3 | 8 | 0 |
| **Total** | **22** | **120** | **32** | **142** | **32** |

Not run: in `logs` (no code), skills 8-11 have nothing to review. Skills 2 and 4 ran in the kit only (plan). fewer-permission-prompts saw this cloud session's transcripts only (73 files), not the Administrator's local ones.
Content check: the kit's `scripts/check_content.py` passes on all 13 reports (6 repos have no local copy in cached mode; the kit copy was used).

## Kit items (32 kit-owned findings, grouped into 9 items)

| Item | Severity | Findings | Fix |
|---|---|---|---|
| K1 Content-check hook does not cover the artifact publish tools or Workflow | MAJOR | KIT-01, KIT-07 | Widen the PreToolUse matcher; add a test that each outbound tool name matches. |
| K2 `nipr_guard.py` misses common forms of invariants 1, 2, 5, 6 | MAJOR | KIT-02, KIT-03, LVE-01..07 | `$x | iex`; `-ExecutionPolicy:Bypass`, quoted and short prefixes; `InvokeScript`/`NewScriptBlock`; TLS 1.0 enum and numeric values; multi-line `Add-Type`; narrow the test-file exemption; stricter reviewer-comment match; self-tests for each. Strengthens a guard; weakens none. |
| K3 Cached-mode clones: hooks and start steps name kit scripts that are not there yet | MAJOR | ANX-02, KAN-05, SCH-15, KIT-08, ION-06, KAN-06, ANX-07, SCH-14, KIT-12 | Stop hook: skip when its file is missing; guards: one stderr line when missing or on error; AGENTS.md start step: install the kit first in cached mode, and point to the SessionStart hook instead of running first_use_check.py twice. |
| K4 DoD hard rules name `dod-security`/`nipr-safe`, not `preset: dod` | MAJOR | CRM-02 | Say "on, or set by a preset" in the 4 rule texts (hard-rule text: needs the Administrator's exact approval). |
| K5 Content scan fails open when `.check` cannot be read from a git ref | MINOR | SPR-01 | Add the UNREADABLE marker so the DoD tier fails closed. |
| K6 Read-only commands prompt for permission | MINOR | KIT-04, KIT-05 | Proposal only: allow rules for the start scripts and plain read commands. An allow entry is a guard change; not applied without the Administrator's exact approval. |
| K7 Kit docs out of date | MINOR | KIT-06, KIT-09, KIT-10, KIT-13 | Schema table rows, function names in place of line numbers, kit time-zone fallback, DoD examples in the dod block. |
| K8 GEMINI.md skills pin has no check | MINOR | KIT-11 | A release check that fails when `docs/account-skills/` changed after the pinned commit. |
| K9 Code tidy | NIT | SPR-09, LVE-19, LVE-20 | Dead `except`, `contextlib.suppress`; split of the 2 largest scripts is a later item. |

## Fleet-wide (not a fix in this sweep)

- Kit versions behind 25.1.2: anax 25.1.0; SPAR, 36-3003.Z, 65-601.Z 24.0.0; sofos-source 22.2.0; no-more-beyond and transcription_assistant 13.1.1 (old role word, 5 hard rules missing). Fix: the next kit-update wave (DEC 2026-12-03).

## Next

Phase 2 (plan step 4-6): one pull request per repo for the project-owned MAJOR and MINOR findings, one kit pull request for K1-K5, K7-K9, each with a fresh review. No merge without the Administrator's yes.
