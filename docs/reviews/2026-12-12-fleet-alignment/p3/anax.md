# Own-layer prompt audit: anax

Target model: current Claude model. Read-only copy at main. Method: prompt-audit pattern scan plus the extra checks in the brief. Note: kit scripts (nipr_guard.py, code_standard.py, writer_check.sh, check_content.py) are not in the tree because the repo runs the kit in cached mode (`.claude/settings.json` hooks; `scripts/kit`). A missing file named in the lock is therefore not proof of staleness; findings that depend on it are marked low confidence.

## Word counts

| File | Words | Loaded |
|---|---|---|
| AGENTS.md (whole; CLAUDE.md is 1 word, `@AGENTS.md`) | 1614 | always |
| AGENTS.md own part (Commands + Project rules, lines 58-74) | 188 | always |
| docs/project-rules.md | 85 | on demand (AGENTS.md line 71 says "read it before data files, tests or pushes") |
| docs/rules/results-email.md | 46 | on demand |
| docs/code-standard-project.md (rule doc named at AGENTS.md line 72) | 961 | on demand |
| docs/engine.md (named at lines 63, 68, 70) | 12011 | on demand |
| docs/window-design.md (named at line 73) | 5542 | on demand |
| .claude/skills/*/PROJECT.md | none exist | - |
| Repo-specific skills/agents | none (all in `.check.lock`) | - |
| .claude/settings.json (guard file, not audited for wording) | 523 | always |

## Findings

| id | file:line | pattern | why it is a problem | proposed fix | conf | sev |
|---|---|---|---|---|---|---|
| A1 | AGENTS.md:74; docs/rules/results-email.md:16 | contradiction with kit; duplicate | Rule says trash the round e-mail "once its results are on origin/main". Kit round skill step 10 (.claude/skills/round/SKILL.md:54) and docs/rules/rounds.md:5 say trash "immediately after intake" and report the count. Two timings for one irreversible-ish action; the file repeats the AGENTS line with no added text. Also ion and archon do not carry this rule, so the fleet differs. | Keep one line in AGENTS.md that names only the delta (trash after results are on main, not at intake) and delete docs/rules/results-email.md. Ask the Administrator which timing wins. | medium | MAJOR |
| A2 | docs/code-standard-project.md (row X2) | stale pointer | Says "Engine PowerShell runs on Windows PowerShell 5.1 (AGENTS.md "Project rules")". That text is now hard rule 6, not a Project rule. | Change to `(AGENTS.md hard rule 6)`. | high | MINOR |
| A3 | AGENTS.md:72 | stale or unverifiable reference; repeats a check | "enforced by `scripts/code_standard.py`": file is not in the tree (cached kit mode). A rule that names the enforcing script repeats what check.sh already does. | Drop "enforced by ..." (check.sh header names the check). | low | MINOR |
| A4 | AGENTS.md:68 and :70 | duplicate own-layer lines | Both lines only point at docs/engine.md and say the same split (engine files / who owns what). | Merge into one line: engine files and the Anax/app split are in docs/engine.md "How an app gets the engine". | high | MINOR |
| A5 | AGENTS.md:73 | procedure in always-loaded file | "read and record UI decisions in docs/window-design.md" sends an agent to a 5542-word file on any task. | Say "when you change the window, read ... first". | medium | MINOR |
| A6 | docs/project-rules.md:1-3 | history note in a rule file | Preamble explains why the file exists (AGENTS.md size cap, "moved ... text unchanged"). Every session that reads it pays for history, not rules. | Delete lines 1-3 text except the title; keep the three rules. | high | MINOR |
| A7 | AGENTS.md:67 | duplicate of kit and of 3 other repos | Central log line repeats .claude/skills/project-log/SKILL.md section "A central log in another repo"; same line in ion, archon, schima with only the project name changed. | Candidate for the kit (project-name placeholder). Leave until the Administrator moves it. | medium | MINOR |
| A8 | docs/project-rules.md:7 | repeats a check; hard-rule adjacent | "push without denylist fails" is what the content check already does. The denylist handling ("never open it") is a safeguard. | hard-rule: Administrator only. Propose nothing. | high | MINOR (no change) |
| A9 | docs/engine.md:3, :36 and others | size; possible fossils | 12011 words on demand; line 36 still names `scripts/build_paste_bundles.py` and `rhope-ops/90-161.Z` as the working example. | Out of scope for this pass; schedule a prompt-audit of docs/engine.md. | low | MINOR |

No shouting words (MUST, ALWAYS, CRITICAL, capital NEVER) in the own layer. "never" appears in lower case in lines 69 and project-rules.md:7 and is plain.

## Proposed diff (MAJOR and high-confidence MINOR)

A1 needs the Administrator's choice of timing; the diff assumes the project timing stays and the kit round skill is the base. Hard-rule text is untouched.

```diff
--- a/AGENTS.md
+++ b/AGENTS.md
@@ Project rules
-- **Engine source (26-11-14; 26-11-17):** files listed in `docs/engine.md` "How an app gets the engine".
+- **Engine (26-11-14; 26-11-17):** files and the Anax/app split: `docs/engine.md` "How an app gets the engine".
 - **App repos (26-11-15):** ...
-- **Anax and the app (26-11-14; 26-11-17):** Anax owns the computer/run (platforms only, never app objects), installs apps, and starts local copies (`docs/engine.md`).
 ...
-- **Window (26-11-14):** read and record UI decisions in `docs/window-design.md`.
+- **Window (26-11-14):** before a window change, read `docs/window-design.md`; record UI decisions there.
-- **Results e-mail (26-11-30).** Move the round e-mail to Gmail trash once its results are on `origin/main`: `docs/rules/results-email.md`.
+- **Results e-mail (26-11-30).** Move the round e-mail to Gmail trash once its results are on `origin/main` (not at intake; this overrides round skill step 10).
```
```diff
--- a/docs/rules/results-email.md
+++ /dev/null
(delete the file; its only line is in AGENTS.md)
```
```diff
--- a/docs/code-standard-project.md
+++ b/docs/code-standard-project.md
-Engine PowerShell runs on Windows PowerShell 5.1 (AGENTS.md "Project rules").
+Engine PowerShell runs on Windows PowerShell 5.1 (AGENTS.md hard rule 6).
```
```diff
--- a/docs/project-rules.md
+++ b/docs/project-rules.md
-# Anax project rules (moved from AGENTS.md, text unchanged)
-
-The three rules below moved out of AGENTS.md ... AGENTS.md points here.
+# Anax project rules
```
Edits to AGENTS.md are Project-rules text: the Administrator approves the exact text (rule-text hard rule). Edits to the kit-owned skill are not proposed.
