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
- Limits (rounds 1-3): 3 cases, 3 runs each; a change under 0.15 is noise. The no-skill arm of `judgment-steps` scored 0/3 once (old grader) and 3/3 in the other 6 rows. The account skill changes only when the Administrator saves the new text (a skill card); this repo holds the copy.

## Round 4: gate conflict fix (the Administrator's choice "Fix the gate conflict first", 2026-12-03)

Change: step 1 defines a "guard case": it tests that the skill does not use one of its rules where that rule does not apply, its grader fails a reply that uses the rule there, and `evals/README.md` names each one with its rule (at most 2); step 2 keeps a guard case although the no-skill arm passes it, and its gate covers only the other cases; output contract item 2 marks guard cases. Guard cases here: `typo-fix`, `judgment-steps`.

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
- Fresh review of round 4 (subagent, opus, on 2eb694e): 1 MAJOR, 6 MINOR. MAJOR: "does not over-reach" was open, and the gate checked only a name in the README, so any weak case could be called a guard case. Fixed: the definition names a rule of the skill, the grader must fail a reply that uses that rule where it does not apply, the README names the rule, and at most 2 guard cases. MINOR fixed: "3 cases" counts, the README results line, the word "over-reach". MINOR kept, said here: the rewritten prompt says "Follow the gate of that step exactly", which pushes toward the step 2 text; the old skill's 0/3 depends partly on that push. The no-skill arm of the new case varied (2/3, 0/3).
- Re-run after the review fix (new skill, all 4 cases, 3 runs, USD 1.06): fixed-steps 3/3 (no skill 0/3), guard-case-kept 3/3 (no skill 1/3), judgment-steps 2/3 (no skill 3/3; the failed run had a split judge vote, PASS FAIL FAIL), typo-fix 3/3 (3/3). Overall 0.92, mean delta 0.33. The fix did not change point 8; with this point 8 text the with-skill arm of `judgment-steps` scored 1/3, 3/3, 3/3, 3/3 and now 2/3. This is the loose `judgment-steps` grader (open item above), not the guard-case change. Confidence: medium.
- Known exception to skill step 5 ("no grader scores lower with the skill than without it"): in the last run `judgment-steps` scored 2/3 with the skill and 3/3 without: one run of 3 flipped, with a split judge vote (PASS FAIL FAIL). The guard-case fix does not change point 8 or this case. Cause: not verified. The eval runner deleted the traces, so the with-skill trace was not read. Guess (confidence: low): judge noise on the loose grader (open item above); the same point 8 text scored 1/3 to 3/3 in earlier rounds.
- Re-review of the fixes (subagent, opus, on 10aae39): 0 MAJOR, 4 MINOR, all fixed after the Administrator's choice "Fix the 4 MINOR, then merge" (decision card, 2026-12-03): the step 2 gate also checks that each guard grader fails a reply that uses its rule; the `typo-fix` rule is "The bar (8 points)"; the change note gives the round 4 scores; this step 5 exception is stated.
- Review of the MINOR fixes (subagent, haiku, on 261d7a8): 1 MAJOR, 3 MINOR. MAJOR: the step 5 exception above gave a cause without proof and no trace read; now stated as not verified. MINOR fixed: the `typo-fix` rule name, the decision source. MINOR kept: the `judgment-steps` README line was reworded with the others (same rule).
