# Rule conflict check: skill-slice guard pointer (2026-11-30)

Changed rule line (AGENTS.md "Defaults", **Skills**): one sentence appended at the end: `Enforced: a PreToolUse hook blocks a shell slice of a SKILL.md.` Nothing else in the line changed. Plan: [2026-11-30-metrics-plan.md](2026-11-30-metrics-plan.md).

Only a default changed (rule-change skill, "Conflict check", step 4: short record).

Step 1 of "Steps" (search for the same topic):
- AGENTS.md: the only line about skill slices is this **Skills** line, which already says "a slice read through the shell misses steps". The new sentence names its enforcement; no other line gives a different order.
- docs/DECISIONS.md: the 2026-11-20 rows (skill use plan, kit 6.0.0) set "load the whole skill ... with the Skill tool, else read the whole file". The hook enforces that text; no row allows a slice.
- Skill files: no kit or fleet skill tells an agent to grep, sed, head, tail, cat or awk a SKILL.md (searched `.claude/skills/*/SKILL.md` in archimedes_lever, anax, ion, kanon, schima on 2026-11-30).

Result: no conflict, no overlap.

rule-conflict-check: 8c3194018ca4
