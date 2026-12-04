MINOR
- `docs/account-skills/skill-quality/SKILL.md`: the bar has 8 points; new point 8 "Medium": a step that runs the same commands every time and decides nothing is a script call kept with the skill; a step that reads evidence or makes a choice stays prose.
- `docs/account-skills/skill-quality/evals/`: 4 cases (fixed-steps, judgment-steps, typo-fix, guard-case-kept). Results: `docs/reviews/2026-12-04-proposals-wave2-eval.md` (rounds 1-3, 3 cases: new 1.00, old 0.67, no skill 0.67; round 4, 4 cases: last run 0.92, mean delta 0.33).
- `docs/account-skills/skill-quality/SKILL.md` steps 1-2 and output contract: a "guard case" (tests that the skill does not use one of its rules where that rule does not apply; at most 2, each named with its rule in `evals/README.md`) is kept although the no-skill arm passes it; the step 2 gate covers only the other cases. New eval case `guard-case-kept`.
- `GEMINI.md`: the account-skills pin moves to the commit with the new copy.

Projects: nothing. The Administrator saves the new account skill text from the skill card.
