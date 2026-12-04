# Rule conflict check: proposals audit wave 1 (2026-12-04)

- Changed line (AGENTS.md "Lean instructions", a default): "procedures become skills" becomes "procedures become skills (their fixed steps become scripts)". Full list: `python3 scripts/bloat_check.py --rules`.
- Steps step 1: no other line in AGENTS.md or docs/DECISIONS.md gives a different order for the same case.
- Reviewer: a fresh general-purpose subagent on the same model tier, given only the changed lines, the whole AGENTS.md, docs/DECISIONS.md and the brief of `.claude/skills/rule-change/SKILL.md` "Conflict check" step 1.

Result: 0 MAJOR. 3 MINOR conflicts, 1 MINOR overlap, 2 MINOR decision rows partly contradicted. Recorded; they do not change the rule text ("Conflict check" step 3).

- C1: "One home" says reuse existing code first. A fixed step that an existing tool already does should call that tool, not a new script. "One home" still applies, since it asks for a one-line reason for each new build.
- C2: "Kit files": a project changes a kit skill only through PROJECT.md or a kit update. The new clause does not widen that.
- C3: hard rule "Guards and checks": a change to `.claude/` or to a script a hook runs needs the Administrator's request. "Order of authority" already settles it (the hard rule wins).
- O1: a skill that keeps its step text and also gets a script has two homes. The new `rule-change` tier 2 says the skill keeps only the judgment steps.
- D1: row 2026-11-30 ("look for what exists first"): the same case as C1.
- D2: row 2026-11-13 ("procedures ... live in kit skills"): the skill stays the entry point and calls the script, so the row still holds.

rule-conflict-check: a7ccc1c2e8fe
