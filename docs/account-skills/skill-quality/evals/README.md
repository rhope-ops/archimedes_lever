# skill-quality evals

Run: `claude plugin eval <plugin dir with this skill> --runs 3` (with-without ablation).
Results and the fresh review of point 8 "Medium": `docs/reviews/2026-12-04-proposals-wave2-eval.md`.

Guard cases (the no-skill arm is expected to pass them; skill step 2): `typo-fix` (the bar must not run for a typo) and `judgment-steps` (point 8 must not script a decision).
