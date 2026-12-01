# Rule Conflict Check — Kit v23.0.0 (`## Defaults` Compression & `<!-- dod -->` Markers)

Date: 2026-12-01  
Scope: `AGENTS.md` (`## Defaults` compression only; `## Hard rules` lines 33–36 wrapped verbatim in `<!-- dod -->` / `<!-- /dod -->` with zero wording changes)  
Rule change skill § Conflict check #4 (defaults only — step 1 check recorded below; fresh independent PR reviewer will also review the full diff before merge).

## Changed Rules (Defaults Only)
All 19 bullets in `## Defaults` tightened for token efficiency (< 4,800 session-load tokens) without weakening any obligation, enforcement pointer, or skill/script path. `## Hard rules` wording is byte-identical to `origin/main` (lines 33–36 wrapped in `<!-- dod -->` / `<!-- /dod -->` markers so DoD repos keep identical Hard Rules while non-DoD repos omit them).

## Step 1 Search Against `AGENTS.md` & `docs/DECISIONS.md`
- Checked all sections of `AGENTS.md` (`Order of authority`, `Hard rules`, `Defaults`, `Commands`, `Project rules`) and `docs/DECISIONS.md`:
  - Zero conflicts between tightened `## Defaults` and `## Hard rules`.
  - All skill paths (`.claude/skills/{deliver,verify,data-change,rule-change,handoff,audit,project-log,delegate,kit-update}/SKILL.md`), script paths (`scripts/first_use_check.py`, `scripts/session_checkin.sh`, `scripts/check_review_record.py`, `scripts/git-hooks/pre-push`, `scripts/check.sh`, `scripts/bloat_check.py`), and workflow paths (`.github/workflows/review-record.yml`) remain intact (`python3 scripts/bloat_check.py --rules` and `--skills` pass with 0 missing paths, 0 orphan skills, 0 vague-word warnings).
  - DoD exception in `Handoff` (`dod-security: on` or `nipr-safe: on` -> repo only) preserved verbatim in meaning, matching PR #269 / `docs/DECISIONS.md` line 22.
  - Approved under Fleet Master Plan v6 `DEC 1a` & `F07` (2026-12-01).

rule-conflict-check: 4c2a73cce2b7
