MAJOR
- AGENTS.md "Lean instructions": "procedures become skills" becomes "procedures become skills (their fixed steps become scripts)".
- `.claude/skills/rule-change/SKILL.md` "Where it belongs": a new tier 2, "It has steps that are the same each time: put them in a script in `scripts/`; the skill (tier 3) calls the script and keeps only the judgment steps." The old tiers 2-5 become 3-6.
- `.claude/skills/deliver/SKILL.md` step 8: "List the steps you ran as typed commands (not a script in `scripts/`), in the report and in the pull request text. If a step in that list is also in the list of the last merged pull request, add a Suggest item (speed-up) for a script."
- `.claude/skills/audit/SKILL.md`: item 10 says "steps a person or an agent repeats by hand"; "Time a new repeatable process" points to deliver step 8 in place of its own trigger.
- Source: wave 1 of `docs/reviews/2026-12-04-proposals-sme-audit.md` (findings 1, 2 and 5).

Projects: take the new AGENTS.md line and the 3 skills at the next kit-update. Nothing else.
