# Own-layer prompt audit: ion

Target model: current Claude model. Read-only copy at main. The repo runs the kit in cached mode, so kit scripts named in the lock may be absent from the tree.

## Word counts

| File | Words | Loaded |
|---|---|---|
| AGENTS.md (whole; CLAUDE.md is `@AGENTS.md`) | 1630 | always |
| AGENTS.md own part (Commands + Project rules, lines 58-72) | 205 | always |
| .claude/skills/deliver/PROJECT.md | 71 | when the deliver skill loads |
| docs/code-standard-project.md (named at AGENTS.md:71) | 173 | on demand |
| docs/MAINTAINER_GUIDE.md (named at :63) | 1275 | on demand |
| docs/ARCHITECTURE.md (named at :64) | 158 | on demand |
| docs/rules/, other skills, agents | kit-owned (in `.check.lock`) | - |
| .claude/settings.json (guard file) | 488 | always |

## Findings

| id | file:line | pattern | why it is a problem | proposed fix | conf | sev |
|---|---|---|---|---|---|---|
| I1 | AGENTS.md:62 | stale command | Build lists `scripts/build_paste_bundles.py`. File does not exist; fleet rule FR-3 (docs/standards/fleet-modules.md:45) forbids a local copy; tests/test_paste_bundles.py:110 asserts it is absent. docs/NEXT_PROMPT.md:25 already says to replace it (and cites the wrong line, 55). An agent that runs "Build" fails. | Replace with `python3 scripts/anax_stub.py build --no-ps1-twin` and `python3 scripts/check_paste_manifest.py` (wording from docs/NEXT_PROMPT.md:25). | high | MAJOR |
| I2 | .claude/skills/deliver/PROJECT.md:5 | stale names; conflict with kit | Says "lane C and each case of 'The Administrator's approval' still wait". Kit has lanes A and B only (AGENTS.md Default 3) and no section named "The Administrator's approval" (it is hard rule 9). A reader may treat a Lane B merge as not needing the Administrator, or look for a section that is not there. The "ask in one round" step also conflicts with kit Default 1 ("ask only on hard rules"). | Rewrite to name Lane B and hard rule 9. | high | MAJOR |
| I3 | docs/code-standard-project.md:5 | stale link | Points to `rhope-ops/rade` `docs/code-standard-rade.md`; the same extras now live in anax `docs/code-standard-project.md` (RADE moved into Anax; see docs/NEXT_PROMPT.md "RADE move"). | Link to the Anax copy. Verify the target first. | low | MINOR |
| I4 | docs/code-standard-project.md:7 | repeats a check; capital word | "IMMUTABLE NIPR safety" in capitals and links to `scripts/code_standard.py` and `scripts/nipr_guard.py`, which are not in the tree (cached mode). | Plain "NIPR safety"; name check.sh instead of the file links. The NIPR check itself is hard rule 5: do not change what it enforces. | medium | MINOR |
| I5 | AGENTS.md:70 | five rules in one line; overlaps hard rules | One line holds: own CAC sign-in, no admin/service account/stored credentials, ISE paste, no execution-policy change, read-only scans, storage limits. Several repeat hard rules 2, 6 (no recon, platform). Kit "Lean instructions" asks for one rule per line. | hard-rule-adjacent: Administrator only. Propose only a split into 2 lines with the same words; no loosening. | medium | MINOR |
| I6 | AGENTS.md:69 | partial duplicate of hard rule 4 | "a test round sends out only counts" repeats hard rule 4 ("Round results leave as counts and pass/fail only"). The masking half is ion-specific and stays. | hard-rule: Administrator only. Propose nothing. | medium | MINOR (no change) |
| I7 | AGENTS.md:72 | duplicate across repos | Central log line same as anax, archon, schima (project name differs); kit project-log skill already explains it. | Kit candidate; leave. | medium | MINOR |
| I8 | AGENTS.md:60-61 | repeats a check | "pass = last line `CHECK PASS`", "pass = `findings=0`" are printed by the scripts; `Windows PowerShell 5.1: the ps51 workflow` is a fragment with no verb. | Keep pass strings (they say what success looks like); rewrite fragment: "Windows PowerShell 5.1 tests run in the `ps51` workflow." | low | MINOR |
| I9 | AGENTS.md:63 | procedure/layout in always-loaded file | Layout line (src/, src/app/, paste/, packs/) is a map; "paste/ generated (never edit)" is the only rule and is enforced by the build `--check`. | Keep; low value to change. | low | MINOR |

No capital MUST/ALWAYS/CRITICAL/NEVER in the own layer apart from I4.

## Proposed diff

```diff
--- a/AGENTS.md
+++ b/AGENTS.md
-- Build: `python3 scripts/build_paste.py`, `scripts/build_paste_bundles.py` (each `--check`). Production data: ...
+- Build: `python3 scripts/build_paste.py` and `python3 scripts/anax_stub.py build --no-ps1-twin` (each `--check`); manifest: `python3 scripts/check_paste_manifest.py`. Production data: ...
```
```diff
--- a/.claude/skills/deliver/PROJECT.md
+++ b/.claude/skills/deliver/PROJECT.md
-... build it without a new 'go'; lane C and each case of 'The Administrator's approval' still wait for the Administrator.
+... build it without a new 'go'; a Lane B merge and each case in hard rule 9 still wait for the Administrator.
```
```diff
--- a/docs/code-standard-project.md
+++ b/docs/code-standard-project.md
-and IMMUTABLE NIPR safety in [scripts/nipr_guard.py](../scripts/nipr_guard.py) (both run by `scripts/check.sh`)
+and the NIPR safety check (both run by `scripts/check.sh`)
```
I1 edits AGENTS.md (Commands, own text): the Administrator approves the exact text. I2 edits a skill PROJECT.md: guard-file path (`.claude/`), Administrator request needed. I3 left without a diff until the link target is checked.
