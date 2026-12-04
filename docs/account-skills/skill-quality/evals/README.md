# skill-quality evals

Run: `claude plugin eval <plugin dir with this skill> --runs 3` (with-without ablation).
Results and the fresh reviews of point 8 "Medium" (rounds 1-3) and of the guard-case fix (round 4): `docs/reviews/2026-12-04-proposals-wave2-eval.md`.

Guard cases (the no-skill arm is expected to pass them; skill step 2):

- `typo-fix`, rule: "When it pays / when not" (the bar does not run for a typo).
- `judgment-steps`, rule: point 8 "Medium" (a step that makes a choice stays prose; it is not scripted).
