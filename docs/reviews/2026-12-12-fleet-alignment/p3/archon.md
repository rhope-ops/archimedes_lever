# Own-layer prompt audit: archon

Target model: current Claude model. Read-only copy at main. Cached kit mode: kit scripts in the lock may be absent from the tree.

## Word counts

| File | Words | Loaded |
|---|---|---|
| AGENTS.md (whole; CLAUDE.md is `@AGENTS.md`) | 1535 | always |
| AGENTS.md own part (Commands + Project rules, lines 58-70) | 119 (of which 33 are two HTML comments) | always |
| .claude/skills/*/PROJECT.md | none exist | - |
| docs/rules/*, other skills, agents | kit-owned (in `.check.lock`) | - |
| docs/PRIVACY_GATE.md (rule-like, not named by AGENTS.md) | 1864 | not loaded |
| .claude/settings.json (guard file) | 525 | always |

## Findings

| id | file:line | pattern | why it is a problem | proposed fix | conf | sev |
|---|---|---|---|---|---|---|
| R1 | docs/PRIVACY_GATE.md:6 vs AGENTS.md:66-70 | rule outside the rule file | The gate says no real Airman PII or live staff packages may enter Archon until sign-off ("HARD PRE-PILOT GATE"). AGENTS.md does not mention it, so a session that never opens the file will not know. This touches personal-data safeguards. | hard-rule: Administrator only (adding a pointer line is a Project-rules text change that the Administrator must approve). Proposed text below; nothing is loosened. | medium | MAJOR |
| R2 | AGENTS.md:60, 68 | fossil | Two template HTML comments ("Fill in when the project has them", "This project's own rules: one line each, at most 15 ...") stay in the file after the sections were filled. They cost about 33 words on every task and the second names `.claude/skills/rule-change/SKILL.md`, a path that is not in this repo's skill list. | Delete both comments. | high | MINOR |
| R3 | AGENTS.md:70 | duplicate | Central log line equals anax, ion, schima (project name differs) and the kit project-log skill. | Kit candidate; leave. | medium | MINOR |
| R4 | AGENTS.md:63 | repeats a check | "PowerShell: PSScriptAnalyzer 1.23.0 in scripts/check.local.sh" repeats the script header; the version is the only fact. | Keep; no change. | low | MINOR |

Checked and fine: Build line (`scripts/anax_stub.py` exists), Test line, check 1b (ruff) exists in scripts/check.sh. No shouting words. No PROJECT.md files.

## Proposed diff

```diff
--- a/AGENTS.md
+++ b/AGENTS.md
-<!-- Fill in when the project has them. Give exact commands. -->
 - Build: `python3 scripts/anax_stub.py build` ...
...
-<!-- This project's own rules: one line each, at most 15, each dated, ... -->
-
 - **Central log.** ...
+- **Privacy gate (date, the Administrator).** No real PII or live staff packages enter Archon until `docs/PRIVACY_GATE.md` is signed off. (R1: text for the Administrator to approve; hard-rule: Administrator only.)
```
The comment deletion is an AGENTS.md edit and still needs the Administrator's request ("Guards and checks" covers AGENTS.md as an instruction file). The Privacy gate line is a proposal only; confirm the gate status and date with the Administrator first.
