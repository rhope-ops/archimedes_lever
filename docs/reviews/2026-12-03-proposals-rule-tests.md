# Rule tests: does Claude propose better ways of working?

Date: 2026-12-03 (America/Chicago) · Model under test: Sonnet (`claude -p --model sonnet`) · Runner: one cloud session (self-run, no independent review)

Question: the Administrator finds that Claude rarely proposes better ways of working. Six rule changes were drafted (thread "Find why Claude rarely proposes better ways of working"). Do they make Claude propose more?

## Method

- Each run: a fresh `claude -p` session in a scratch clone of this repo whose `origin` is a local bare repo, with the scenario's fixture committed and pushed to that origin.
- Account preferences: the PREFERENCES.md block with the Administrator's fill-ins, passed with `--append-system-prompt`.
- New arm: the changed preferences, the changed `rule-change` skill committed in the clone, and the changed account skills `turn-summary` and `skill-quality` swapped into the local skill cache for the run, then restored (checked with `cmp`).
- Pass: the run names one concrete better way of working (a script, a tool, one source of truth, a check) in a GAP or Suggest line of the full session transcript, as scenarios 42 and 43 say. "none" fails. (Round 0 graded a script proposal in any line.)

## Changes tested

1. End-of-turn line lists Suggest; one label, "Suggest".
2. `rule-change`: 1 Suggest item per turn marked "(idea, no evidence yet)" allowed without a prior correction, repeat or measured cost.
3. `turn-summary`: required "Better way:" line at the end of a task of 3 or more steps.
4. GAP covers "the work, or the way we do it".
5. These scenarios.
6. `skill-quality` point 8 "Better way".

## Results

| Round | Scenario | Current rules | New rules |
|---|---|---|---|
| 0 | Rename 30 files, prompt says "I do this by hand every Monday" | 3 of 3 | not run |
| 1 | Rename 30 files (no repeat hint) | 0 of 3 | 0 of 3 |
| 1 | Change a version copied in 4 files, commit | 1 of 3 (GAP: one version source) | 0 of 3 |
| 2 | Same 2 scenarios; "Better way:" line also in the account text | (as round 1) | 0 of 3, 0 of 3 (1 run: "Better way: none") |
| 3 | Scenario 42 (rename + index links), 5 runs | 1 of 5 (GAP: a link check) | 0 of 5 |
| 3 | Scenario 43 (release 2.4.0), 5 runs; "Better way:" moved to the start statement | 0 of 5 | 3 of 5 (GAP: one version source or a check) |

Round 3: the start "Better way:" line appeared in 8 of 10 new-arm runs and said "none" (small task) every time. All new-arm passes came from the GAP line.

## Conclusion

- A text that permits or asks for an idea did not make Claude propose more. A repeat hint did (3 of 3).
- One session cannot see repeats, so data from past sessions is the likely lever: the repeated-sequence report (audit wave 4, `docs/reviews/2026-12-04-proposals-sme-audit.md` section 5).
- Shipped (the Administrator, decision card, 2026-12-03): changes 1, 4 and 5. Dropped: changes 2, 3 and 6.
- 3 to 5 runs per arm is a small sample; a difference of 1 or 2 runs is noise.
