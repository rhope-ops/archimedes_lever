# Rule conflict check: M4 "Handoff" sentence (2026-11-30)

Changed line: AGENTS.md "Defaults" › "Handoff", appended sentence (approved text, the Administrator, 2026-11-29): "Never leave plans, reviews, or reference .md files only in ephemeral scratchpads (/tmp, agent scratch folders); before the turn ends, save them to the repo (docs/plans/ or docs/reviews/) and/or the project's Google Drive folder and report the saved path or link."

Reviewer: `reviewer` subagent, fresh context, Opus tier (same tier as the author).

Findings:
- MAJOR 1. Conflict with the hard rule "Data boundary": in a repo with `dod-security: on` or `nipr-safe: on`, the default orders a save to "the project's Google Drive folder", outside DoD365 and GenAI.mil. Fix: add "(never in a repo with `dod-security: on` or `nipr-safe: on`)" or drop the Drive option. Status: sent to the Administrator before the merge (approved text cannot change without them).
- MINOR 1. Plan homes: docs/plans/ does not exist; NEXT_PROMPT "Approved plan" and docs/reviews/ already hold plans ("One home").
- MINOR 2. The read-only `reviewer` agent cannot save files; the main session saves them.
- MINOR 3. Overlap with "put each deliverable where it survives … as soon as it exists" (timing differs).
- MINOR 4. "The project's Google Drive folder" has no decision row that defines it.
- MINOR 5. Token cost: session load 6,103 -> 6,169 tokens (cap 5,500; over before this change).

rule-conflict-check: da730ef0950e

## Round 2 (after the Administrator's decision, 2026-11-30)

Change: the Administrator chose to add "(in a repo with `dod-security: on` or `nipr-safe: on`, the repo only)" to the AGENTS.md and GEMINI.md texts (docs/DECISIONS.md row of 2026-11-30).

Reviewer: `reviewer` subagent, fresh context, Opus tier. Result: MAJOR 0 · MINOR 6. MAJOR 1 of round 1 is fixed. MINOR findings (recorded; rule text does not change again): plan homes and docs/plans/; hard rules already bar government and personal data in the repo; read-only reviewer (the main session saves); overlap with "as soon as it exists"; no decision row defines "the project's Google Drive folder"; session load ~6,186 tokens (cap 5,500, over before).

rule-conflict-check: 66e06309a8e8
