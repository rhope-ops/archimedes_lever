MAJOR
- AGENTS.md "Lean instructions": "procedures become skills" becomes "procedures become skills (their fixed steps become scripts)".
- `.claude/skills/rule-change/SKILL.md` "Where it belongs": a new item 2, "It has steps that are the same each time: put them in a script in `scripts/`; the skill (item 3 below) calls the script and keeps only the judgment steps." The old items 2-5 become 3-6; item 3 says "judgment steps".
- `.claude/skills/audit/SKILL.md` item 10: "steps a person repeats by hand, or an agent runs as typed commands (not a script in `scripts/`), that a script could do".
- `.claude/skills/deliver/SKILL.md` step 5: before the merge, add a `Hand steps:` line to the pull request text (steps of 2 or more typed commands that are not deliver steps 0-8 or a script). Step 8: compare it with the line of the pull request merged just before; a step with the same program and subcommand in both gets a Suggest item (speed-up) for a script, unless a docs/DECISIONS.md row declined one.
- `.claude/skills/audit/SKILL.md` "Time a new repeatable process": points to deliver steps 5 and 8, and applies the same test to reviews and audits.
- Source: wave 1 of `docs/reviews/2026-12-04-proposals-sme-audit.md` (findings 1, 2 (narrowed) and 5).

Projects: take the new AGENTS.md line and the 3 skills at the next kit-update. Nothing else.
