# Own-layer prompt audit: schima

Target model: current Claude model. Read-only copy at main. Cached kit mode: kit scripts in the lock may be absent from the tree.

## Word counts

| File | Words | Loaded |
|---|---|---|
| AGENTS.md (whole; CLAUDE.md is `@AGENTS.md`) | 1620 | always |
| AGENTS.md own part (Commands + Project rules, lines 58-73) | 196 (33 are two HTML comments) | always |
| .claude/skills/round/PROJECT.md | 39 | when the round skill loads |
| docs/rules/fleet-choices.md | 69 | on demand |
| docs/rules/results-email.md | 61 | on demand |
| docs/rules/rounds.md, other skills, agents | kit-owned (in `.check.lock`) | - |
| .claude/settings.json (guard file) | 533 | always |

## Findings

| id | file:line | pattern | why it is a problem | proposed fix | conf | sev |
|---|---|---|---|---|---|---|
| S1 | AGENTS.md:61 | stale command and path | Build says `python3 scripts/build_paste_bundles.py` and "bundles in `scripts/gov/paste/`". Neither exists: bundles are in `paste/`, built by `scripts/anax_stub.py` from `scripts/paste_bundles.json` + `scripts/anax.lock.json` (see that file's `_doc`). docs/standards/fleet-modules.md:45 (FR-3) forbids the local script. An agent that runs Build fails. Same stale name in docs/tools.md:41 and docs/ARCHITECTURE.md:12. | Replace with `python3 scripts/anax_stub.py build` (`--check` = up to date); output `paste/`. Confirm the exact stub options (archon uses plain `build`, ion `build --no-ps1-twin`). | high | MAJOR |
| S2 | AGENTS.md:73; docs/rules/results-email.md:18 | contradiction with kit; duplicate | "once all its results are on origin/main" vs kit round skill step 10 and docs/rules/rounds.md:5 "immediately after intake". File repeats the AGENTS line. Same issue as anax A1. | One AGENTS line stating the override; delete docs/rules/results-email.md. Ask the Administrator which timing wins. | medium | MAJOR |
| S3 | AGENTS.md:71; docs/rules/fleet-choices.md:9 | duplicate | The rules file holds the same sentence as the AGENTS line plus frontmatter ("name", "description": it reads like a skill but is not) and a "Source: moved here unchanged" note. 69 words for one rule stated in 36. This is an approval rule: do not weaken it. | Delete the file and the pointer; keep the AGENTS line. (Text moves only, same words.) | high | MINOR |
| S4 | .claude/skills/round/PROJECT.md:5 | vague references | "raise the revision" with "the project tool" and "name the revision rule in the reviewer brief": neither the tool nor the rule is named; the kit skill (SKILL.md:27) says the same "with the project tool". | Name the tool and the rule (for example the `-rNN` suffix of the round bundle name and the command that bumps it). Needs the owner to say which. | medium | MINOR |
| S5 | AGENTS.md:63, 69 | fossil | Two template HTML comments (33 words) left in place; the second names `.claude/skills/rule-change/SKILL.md`, which is not in this repo's skill list. | Delete both comments. | high | MINOR |
| S6 | AGENTS.md:72 | duplicate | Central log line is the same in four repos and in the kit project-log skill. | Kit candidate; leave. | medium | MINOR |
| S7 | AGENTS.md:63 | repeats a check | "pass = `All checks passed!`", "check.sh also runs shellcheck" repeat check.sh output and header. | Cut the shellcheck sentence. | low | MINOR |

No shouting words in the own layer.

## Proposed diff

```diff
--- a/AGENTS.md
+++ b/AGENTS.md
-<!-- Fill in when the project has them. Give exact commands. -->
-- Build: `python3 scripts/build_paste_bundles.py` (Anax `.txt` round bundles in `scripts/gov/paste/`, never edit by hand; `--check` = up to date; engine: `scripts/anax.lock.json`).
+- Build: `python3 scripts/anax_stub.py build` (Anax `.txt` round bundles in `paste/`, never edit by hand; `--check` = up to date; engine: `scripts/anax.lock.json`).
...
-<!-- This project's own rules: one line each, at most 15, ... -->
-
-- **Fleet choices (26-11-19).** A fleet-page choice counts as approval only after the session shows it in full and the Administrator confirms it in their own message: `docs/rules/fleet-choices.md`.
+- **Fleet choices (26-11-19).** A choice the Administrator saved on the fleet page counts as the Administrator's approval only after the applying session shows it in full and the Administrator confirms it in their own message.
-- **Results e-mail (26-11-30).** Move the round e-mail to Gmail trash once all its results are on `origin/main` (the Administrator's own request): `docs/rules/results-email.md`.
+- **Results e-mail (26-11-30).** Move the round e-mail to Gmail trash once all its results are on `origin/main`, not at intake (the Administrator's own request; this overrides round skill step 10).
```
```diff
--- a/docs/rules/fleet-choices.md
+++ /dev/null
--- a/docs/rules/results-email.md
+++ /dev/null
```
Also fix the same stale script name in docs/tools.md:41 and docs/ARCHITECTURE.md:12 (docs, Lane A). All AGENTS.md and `.claude/` edits need the Administrator's request or approval. The Fleet choices line is an approval rule: the proposed text keeps its full meaning, and the Administrator must approve the exact text.
