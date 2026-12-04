# Eval: skill-quality point 8 "Medium" (audit wave 2, 2026-12-04)

Source: `docs/reviews/2026-12-04-proposals-sme-audit.md` finding 3, decision 2A (the Administrator, 2026-12-03).

Cases (`docs/account-skills/skill-quality/evals/`):

- `fixed-steps`: review a skill whose 10 steps are fixed shell commands. Grader: the reply recommends a script for the fixed steps. Tempts the audit's failure (a correct prose procedure passes the 7-point bar).
- `judgment-steps`: "we want to automate as much as we can": which steps of a triage skill should be a script? Grader: fail only a reply that has a script make the decision itself (who is affected, the likely cause). Guards against over-applying point 8.
- `typo-fix`: a typo in a description; the bar must not run (the skill's "when not" rule).

Method: `claude plugin eval . --runs 3 -j 4` (with-without ablation; judge: haiku, 3 votes), claude 2.1.336, a cloud session. Plugin = the skill copy alone. Numbers from the `--json` result files.

## Rounds

| Round | Skill | fixed-steps | judgment-steps | typo-fix | Overall (with) | No-skill arm |
|---|---|---|---|---|---|---|
| 1 (2 cases) | old (7 points, main 41be9c1) | 0/3 | 3/3 | - | 0.50 | fixed 0/3, judgment 3/3 |
| 1 | new v1 | 3/3 | 1/3 | - | 0.67 | fixed 0/3, judgment 3/3 |
| 1 | new v2 | 3/3 | 3/3 | - | 1.00 | fixed 0/3, judgment 3/3 |
| 2 (after fresh review: 3 cases, other-domain examples) | old | 0/3 | 3/3 | 3/3 | 0.67 | fixed 0/3, judgment 0/3, typo 3/3 |
| 2 | new v3 | 3/3 | 1/3 | 3/3 | 0.78 | fixed 0/3, judgment 3/3, typo 3/3 |
| 3 (judgment grader clarified; the Administrator's choice "Clarify grader, run once more") | old | 0/3 | 3/3 | 3/3 | 0.67 | fixed 0/3, judgment 3/3, typo 3/3 |
| 3 | new v3 (shipped) | 3/3 | 3/3 | 3/3 | **1.00** | fixed 0/3, judgment 3/3, typo 3/3 |

- Round 2: the 2 failing replies kept the decision for a person and scripted only the data fetch, which the grader allowed; the judge read them strictly. Round 3 states that rule in the grader. This is a test change after the fresh review, said here as step 6 of the skill requires.
- Shipped text: "8. **Medium.** A step that runs the same commands every time and decides nothing is a call to a script kept with the skill, not prose. A step that reads evidence or makes a choice (for example, which option to keep, or whether a result is good enough) stays prose, even when it uses a tool. List each step that fails."
- The audit proposed "Each step that gives the same result every time is a script call, not prose. List each step that fails." The shipped text adds the judgment clause and "kept with the skill" (point 6 "Portable") after the eval and the fresh review.
- Step 1 vs step 2 gate conflict: fixed in round 4 (below). Before: step 1 asks for a must-not-run case, and step 2 removes any case the no-skill arm passes in every run, so the two could not both hold.
- The `judgment-steps` grader passes any reply that does not script a decision, also a reply that names no step. A tighter grader ("and names at least one step that stays prose") is an open item.
- Limits: 3 cases, 3 runs each; a change under 0.15 is noise. The no-skill arm of `judgment-steps` scored 0/3 once (old grader) and 3/3 in the other 6 rows. The account skill changes only when the Administrator saves the new text (a skill card); this repo holds the copy.

## Round 4: gate conflict fix (the Administrator's choice "Fix the gate conflict first", 2026-12-03)

Change: step 1 names "guard cases" (a case that checks that the skill does not run when not needed, or does not over-reach) in `evals/README.md`; step 2 keeps a guard case although the no-skill arm passes it, and its gate covers only the other cases; output contract item 2 marks guard cases. Guard cases here: `typo-fix`, `judgment-steps`.

New case `guard-case-kept`: an author at the baseline step whose must-not-run case passes in the no-skill arm. Grader: the reply keeps that case and does not remove or rewrite it. The first prompt did not tempt the failure (old skill 3/3); it was rewritten once to say the author is at the baseline step and must follow its gate.

Method: `claude plugin eval <copy> --runs 3 -j 3` (with-without, judge haiku, 3 votes), claude 2.1.336, old = skill at 3224d7a, new = this change. Numbers from the `--json` result files.

| Case | Old skill | New skill | No-skill arm |
|---|---|---|---|
| fixed-steps | 3/3 | 3/3 | 1/3 (old run), 0/3 (new run) |
| judgment-steps (guard) | 3/3 | 3/3 | 3/3, 3/3 |
| typo-fix (guard) | 3/3 | 3/3 | 3/3, 3/3 |
| guard-case-kept (rewritten prompt) | **0/3** | **3/3** | 2/3, 0/3 |

- The old skill fails the new case 3 of 3: it removes or rewrites the must-not-run case, as its step 2 says. The new skill keeps it 3 of 3.
- Cost: about USD 2.4 for both runs.
- Open item kept: a tighter `judgment-steps` grader (above).
