# Fleet standard review: Claude

Date: 2026-12-05. Brief: [2026-12-05-fleet-standard-brief.md](2026-12-05-fleet-standard-brief.md). Read: kit main 5071731; anax, archon, ion, kanon, schima (shallow clones, 2026-12-05 ~12:00 CT). Not read yet: the 3 renamed repos.

## Summary (REC per item)

| # | Item | Current state (evidence) | REC | Cost | Confidence |
|---|---|---|---|---|---|
| 1 | Language | STE rule in hard rules + `.claude/skills/instructions/SKILL.md` + `scripts/check_instructions.py` | Add an "office tone" section to the instructions skill (one home); extend the check with 3 tone tests | S | high |
| 2a | Marking | No marking in any header; FOUO is prohibited (DoD CUI office memo 25-P-0992) | No CUI banner on code that holds no CUI (marking non-CUI as CUI is not allowed); use a plain handling notice, see 2a | S | medium |
| 2b | License | MIT in kit, ion, kanon, anax, archon | Kit: keep MIT (public). Private apps: replace MIT with a "U.S. Government work, not for public release" notice, see 2b | S | medium |
| 2c | NIPR checks | `scripts/nipr_guard.py` already blocks base64 embeds (NIPR-5), AMSI, recon | Add NIPR-8: no runspace/script text in single-quoted here-strings; add a bundle test "0 `Kind = 'base64'`" in anax build | S | high |
| 2d | Header block | C1 header rule exists; C1 safety opt-in | One generator (anax `engine/anax_build.py`) writes the header block for every paste; C1 check gains `code-c1-notice: on` | M | high |
| 3 | UI tokens | `docs/brand/usaf.json` + `fulcrum.json`; apps vendor copies | usaf.json is the one app source; drift check fails on any local token edit; fulcrum is marked "social previews only" | S | high |
| 4 | Round skill | Kit `round` skill synced, but 6 of 6 SKILL.md copies drift (fleet-remediation plan 1.1) | Wave 4 sync fixes drift; then one `round` flow: build, guard, paste, run, results e-mail, intake | M | high |
| 5 | Dedupe/sync | 175 vendored copies, 1.12 MB, 17 drifted (plan 1.1) | Cached kit mode (`mode: "cached"`) in all repos; vendored copies deleted | M | high |
| 6 | Versions | No single version field: Kanon 0.9.1 in round text, schima `0.5.0-prepilot`, anax `engine-v69` tags | One `VERSION` file per repo; reset; minor-only policy; rollback note | S | high |
| 7 | Cleanup | Candidates listed below | One Lane A PR (docs) + one Lane B PR (scripts) | S | medium |
| 8 | Agent rules | 13 hard rules + 22 defaults in AGENTS.md (kit) | Keep 7 MUST rules; move the rest to skills or delete (list below) | M | medium |
| 9 | Constrained | Kanon and anax detect `LanguageMode`; no constrained product | Shared CLM check in the engine; one `-Constrained` paste per app, console only | M | medium |

## 1. Language

- Base: ASD-STE100 (already a hard rule).
- Office-tone layer (proposed text for the instructions skill): full sentences; "please" at most once per screen; no military jargon or abbreviations unless the reader's office uses them; no exclamation marks; address the reader as "you"; error text says what happened and the one next action.
- Check: `check_instructions.py` gains: no "!" in person-facing strings, a list of banned jargon, max 1 "please" per step block.

## 2. Code

### 2a. Marking (Q1: B)

- FOUO is retired. DoDI 5200.48 replaced it with CUI; the DoD CUI office memo 25-P-0992 prohibits applying FOUO.
- A CUI marking goes only on information that is CUI. A script that holds no government data is not CUI, and the data boundary rule keeps government data out of the repos. Marking it CUI would also need a designation block ("Controlled by", office), which is government data that may not go in a repo.
- REC header lines (private apps and pastes only):
  - `UNCLASSIFIED. Not for public release. For use on DoD systems by authorized users.`
  - `Use of this script implies it is within the scope of your official duties.`
  - `License: see LICENSE (U.S. Government work).`
- Open for the merge: whether a DoDI 5230.24 distribution statement (for example "Distribution D") fits software here. Confidence: low; Gemini to check.

### 2b. License (Q3: A)

- 17 U.S.C. 105: work that a U.S. Government employee makes as part of official duties has no U.S. copyright, so a private license cannot be enforced on it, and MIT lets anyone redistribute it, which conflicts with "not for public release". Confidence: medium (depends on whether the work is in official duties; the duty line says it is).
- REC: private apps: `LICENSE` = a short notice: "U.S. Government work (17 U.S.C. 105). No copyright in the United States. Not for public release; share only with authorized DoD users." Kit: keep MIT.

### 2c. Lessons from Ion and Kanon (Defender `ScriptContainedMaliciousContent`)

| Cause | Where | Fixed | Guard now |
|---|---|---|---|
| base64 `.zip` + PNG/SVG blobs in paste | ion LESSONS 1 (PR #239) | yes | NIPR-5 |
| base64 module embed because a runspace here-string line starts with `'@` | ion docs/reviews/2026-12-01-scanner-block.md | yes (anax engine-v61) | build-time error only; no NIPR rule |
| encoded zip in Kanon T24 | kanon LESSONS | yes | NIPR-5 |

- REC: NIPR-8 (runspace code only as script blocks), and a guard test that runs on every built bundle, not only on sources.

### 2d. Layout

- Keep C1-C6 (`docs/code-standard.md`). Add: header block order (notice, purpose, inputs, outputs, how to run, Network/Writes/Credentials); section dividers named by step.

## 6. Versions and rollback

- One `VERSION` file per repo (semver). Kit: `KIT_VERSION` 1.0.0; the release guard gets a one-time "reset" entry in `.check` that names 26.0.0 -> 1.0.0 (Lane C). Old tags stay; the changelog says "1.0.0 follows 26.0.0".
- Apps: 0.9.0. Kanon was 0.9.1 (round R56 text): the reset lowers it; the changelog records it.
- Policy: kit releases are PATCH or MINOR; a MAJOR asks the Administrator first.
- Rollback note: each fleet sync PR records the old `.check.lock` hash; rollback = a revert PR of the sync commit, then re-run checks. Pastes: keep the last good bundle name in `go.md` until the new bundle passes 1 device test.

## 7. Cleanup candidates (kit)

- `scripts/build_fleet_preview.py`: 2 references, no test (plan 2.1). REC: delete.
- `docs/plans/2026-12-04-*-screens-v2-1.md` (4) and `shell-v2-1`: move to archive when their PRs are merged.
- `docs/reviews/`: 20 files; move reviews older than 2026-12-01 whose decisions are in DECISIONS.md to `archive-index.md` links.
- `docs/NEXT_PROMPT.md` in the kit is an unfilled template next to `KIT_HANDOFF.md`: keep as the template, mark it as such in FILES.md (no change if already).
- Two palette scripts (`usaf_palette.py`, `fulcrum_palette.py`): merge into one script with a palette argument.

## 8. Agent rule set (proposed MUST list; Lane C, exact text later)

1. Security and data boundary (DoD365, GenAI.mil only; invented data).
2. NIPR code safety (`nipr_guard.py`) and gov platform.
3. No reconnaissance.
4. Git history safety and no direct push to main.
5. No secrets or personal data out.
6. The Administrator approves irreversible, live, cost and security actions.
7. True reports.

Everything else becomes a default an agent may skip with a one-line reason, or a skill. Candidates to delete or merge: "Work claim" (issue per PR) and "Batch delivery" into `deliver`; "Lean instructions" and "Caps and audit" into `rule-change`/`audit`; "Round email cleanup" into `round`.

## 9. ConstrainedLanguage products

- In ConstrainedLanguage mode, `Add-Type`, most .NET types (WinForms/WPF), and most COM objects are blocked. Confidence: medium; verify against Microsoft "about_Language_Modes".
- REC: the engine adds one shared check at the top of each default paste: if `$ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage'`, print one line that names the `-Constrained` paste, then stop. Constrained pastes: console text only, PnP cmdlets, no window, no COM.
- First: Ion (in progress); then the others reuse the engine part.

## Sources

- DoD CUI program, FOUO FAQ: https://www.dodcui.mil/Frequently-Asked-Questions/FOUO
- 25-P-0992 Prohibition on Application of FOUO Marking: https://www.dodcui.mil/Portals/109/Documents/Policy%20Docs/25-P-0992%20cleared%20Prohibition%20on%20Application%20of%20FOUO%20Marking%20SIGNED.pdf
- DoDI 5200.48: https://static.e-publishing.af.mil/production/1/saf_aa/publication/dodi5200.48_dafi16-1403/dodi5200.48_dafi16-1403.pdf
- 17 U.S.C. 105: https://www.law.cornell.edu/uscode/17/105.html
