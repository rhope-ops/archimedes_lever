# Rule conflict check: sweep follow-ups 2026-12-03

- Changed line: "Rule text" adds "(an IMMUTABLE line changes only in its scope, with the Administrator's approved text)". Full list: `python3 scripts/bloat_check.py --rules`.
- Reviewer: a fresh reviewer subagent on the same model tier, given only the changed lines, the whole AGENTS.md, docs/DECISIONS.md and the brief of `.claude/skills/rule-change/SKILL.md` "Conflict check" step 1.

Findings:

- MAJOR C1: the new clause allows scope edits to an IMMUTABLE line, while that line still says "(cannot be changed)".
- MAJOR C2: "Order of authority" ("hard rules change only by text edit") and the "Hard rules" intro ("Only the Administrator changes one, by a change of its text") allow any approved text change; the clause allows scope only. Line 32 now gives two answers.
- MAJOR C3: the default "Administrator changes" says "The Administrator may change anything (guards/kit)"; the clause limits IMMUTABLE lines.
- MINOR O1: the clause repeats the approval condition of the same sentence.
- MINOR O2: three lines say hard rules change by a text edit; keep the condition in "Rule text" only.
- MINOR D1, D2: the 2026-12-03 rows rest on short answers; they count because the full texts were shown (the plan dialog option, and rhope-ops/archimedes_lever#324 "Proposed").
- MINOR D3: row 2026-11-13 ("approved when the owner merges the PR") predates "Rule text"; history.

The 3 MAJOR findings go to the Administrator before the merge (`.claude/skills/rule-change/SKILL.md` "Conflict check" step 3).

(superseded: the Administrator chose "Drop IMMUTABLE label"; the clause was removed.)

## Second check: "NIPR code safety" without the IMMUTABLE label (the Administrator: "Drop IMMUTABLE label", 2026-12-03)

- Changed line: "IMMUTABLE NIPR code safety (cannot be changed)" becomes "NIPR code safety", same body. The "Rule text" clause above is gone.
- Reviewer: a fresh reviewer subagent on the same model tier, with the same inputs and brief.
- Result: 0 conflicts, 0 overlaps, 0 decision rows contradicted. The label's old clash with "Rule text" and the "Administrator changes" default is gone. Note (not a conflict): the row below the follow-up row still names the rule by its old title, as history.

rule-conflict-check: ccdf8a952cec
