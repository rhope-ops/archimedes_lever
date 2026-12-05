# Fleet standard: merged approach (Claude + Gemini Neon)

Date: 2026-12-05. Inputs: [brief](2026-12-05-fleet-standard-brief.md), [Claude](2026-12-05-fleet-standard-claude.md), [Gemini](2026-12-05-fleet-standard-gemini.md). Status: for the Administrator's approval. Execution after approval: Gemini Hydrogen (medium), after v26.0.0 and Wave 4.

Verified by Claude on kit main (2026-12-05): tag `v1.0.0` exists (`git ls-remote`); `scripts/nipr_guard.py:209` exempts `engine/` and `paste/` from the AMSI check; `.agents/rules/ui-and-html.md:12` still names fulcrum; anax engine and ion `src/` hold 14 runspace calls (`RunspaceFactory`/`AddScript`).

## Agreed (both reviews; REC = do it)

| # | Item | Merged REC |
|---|---|---|
| 1 | Language | Extend `check_instructions.py` + instructions skill with an office-tone layer: steps stay strict STE; UI/prose plain office English; one shared office word list; filler/jargon ban; `.check` key `instructions-tone: office`. |
| 2a | Marking | `UNCLASSIFIED` line, never FOUO or CUI (no CUI in source; GitHub is not a CUI system). Plus the duty line. Private apps and pastes only. |
| 2c | Header | One header block (marking, duty line, purpose, version, license, inputs, outputs, run, Network/Writes/Credentials), written by the anax build for pastes; `code_standard.py` opt-in `code-header-dod: on`. |
| 3 | UI | `usaf.json`/`usaf.css` = only app token source; fulcrum stays for social previews; fix `.agents/rules/ui-and-html.md`; check fails on fulcrum in app CSS. |
| 4 | Round | One round skill; 5-line `PROJECT.md` slot table per app; `Mode` (Full/Constrained) column; no logging of `LanguageMode`. |
| 5 | Sync | Cached kit mode; sync thin files only; `--fleet` batch sync; `kit.config.json` gets nomos/poros/chrysos, drops plugins. |
| 6 | Versions | One `VERSION` file per app (0.9.0); kit `KIT_VERSION` 1.0.0 with tag prefix `kit-v` (`v1.0.0` is taken); one-time release-guard change; CI callers pinned to kit tags; minor-only policy; rollback = revert PR of the sync commit, re-pin tag, point README to the prior paste. |
| 9 | Constrained | Console-only PS 5.1 build per app (no window, no Add-Type, no COM, `Compress-Archive` for zips); screen-only `LanguageMode` check at the top of the default paste that names the `-Constrained` paste and returns; Ion first; CI test with `__PSLockdownPolicy` (verify). |

## Different (the Administrator decides)

| # | Topic | Claude | Gemini | Merged REC |
|---|---|---|---|---|
| D1 | License for private apps | U.S. Government work notice, not for public release | MIT everywhere | **Government work notice** in private apps; MIT in the kit. MIT grants anyone the right to share, which conflicts with "not for public release". Confidence: medium. |
| D2 | Runspace guard | Ban runspace code only in here-strings | Ban all runspaces | **Here-string ban + remove `engine/`, `paste/` from the AMSI exemption + split-base64 and `Assembly::Load` checks.** A full ban breaks 14 live calls. |
| D3 | Agent rules | 7 MUST rules | 9 MUST rules + 6 speed defaults, 2 lanes | **Gemini's 9 + 6** (it adds untrusted input and guards, both needed). Exact text comes in a Lane C PR. |
| D4 | Delete rule tooling | Merge defaults into skills | Delete `bloat_check.py`, `check_review_record.py`, `rule_ablation.py`, `rule-tests.md`, `rule-change` skill, "Role titles" rule | **Delete `rule_ablation.py`, `rule-tests.md`, `rule-change` skill; keep `check_review_record.py` (1 line per PR, cheap) and a trimmed `bloat_check.py` (caps only).** |
| D5 | Cleanup depth | Archive old reviews/plans | Delete closed reviews, trial dumps, `docs/LOG.md`, old marks; fresh DECISIONS/CHANGELOG at kit-v1.0.0 | **Delete (git + tag v26.0.0 keep them)**, but keep DECISIONS rows that are still in force. |

## Order (after approval)

1. v26.0.0 release + Wave 4 sync (open now).
2. Kit PR set (Hydrogen): rules (Lane C), guards (Lane C), tone/header/UI/round (Lane B), cleanup (Lane A/B), 1.0.0 release.
3. Fleet PRs: 8 repos, VERSION 0.9.0, header, sync.
4. Ion Constrained pilot, then other apps.

Rollback: each step is a PR; revert the PR. Next kit change after 1.0.0 is MINOR or PATCH; a MAJOR needs the Administrator first.

## Decisions (the Administrator, 2026-12-05 12:10 CT)

- D1 A, D3 A, D5 A (merged RECs).
- D2 C: one door. Only one reviewed helper in the anax engine creates a runspace; the guard blocks runspaces elsewhere, here-strings with code, base64, and the engine/paste AMSI skip.
- D4: delete `rule_ablation.py`, `rule-tests.md`, the `rule-change` skill, `check_review_record.py` (+ workflow) and `bloat_check.py` (+ test); keep a ~10-line skill-format check in `check.sh`; keep "Role titles" as one default line.
