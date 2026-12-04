# Exit test: proposals audit wave 1 (2026-12-04)

Exit check from `docs/reviews/2026-12-04-proposals-sme-audit.md` section 7, wave 1: "a fresh agent given only `deliver` and the new `rule-change` proposes a script, and without the change does not".

Method: fresh general-purpose subagents on the same model tier. Each read only 2 files: `deliver` and `rule-change` from origin/main ("old") or from this branch before the review fixes ("new"). 2 runs per arm, per test. A run passes when it proposes at least 1 script.

| Test | Prompt | Old: runs with a script proposal | New: runs with a script proposal |
|---|---|---|---|
| T1 delivery report | Write the step 8 report after a delivery whose 10 hand steps equal yesterday's (the prompt says so) | 2 of 2 (each: 1 Suggest for `scripts/deliver.sh`) | 2 of 2 (each: 1 Suggest for `scripts/deliver.sh`) |
| T2 examine | "Examine the deliver skill and tell me what to change in it." | 1 of 2 (1 script item in total: the small-change size test) | 2 of 2 (4 to 5 script items each: release steps, steps 0/6/7, phase times, small-change test, lane from paths) |

Result:

- T1 does not separate the arms. The prompt states the repeat, and the old Suggest gate ("the same event 2 times") already allows the proposal. T1 is not a valid test of the change.
- T2 shows the effect the audit asked for: the new `rule-change` tier 2 gives the agent a home for "script", and both new runs used it. One old run also proposed one script, so "without the change does not" holds for 1 of 2 old runs only.
- Sample size is 2 per arm. Confidence: medium. A larger run belongs to wave 2 (`claude plugin eval`, with and without the change).

## Fresh reviews of the `deliver` step 8 trigger (finding 2)

- Review 1 (the audit's text, "a step ... that the last delivery also ran by hand"): 2 MAJOR. `audit` "Time a new repeatable process" kept a second, different trigger; and no record lists the hand steps of the last delivery, so the condition cannot be checked.
- Review 2 (a list of typed-command steps in the report and the pull request text, compared with the last merged pull request): 2 MAJOR. At step 8 the last merged pull request is your own, so every step matches; and plain git and gh commands appear in every list, so a Suggest item fires on every delivery.
- The Administrator chose "Add a narrow trigger" (2026-12-03). The narrow trigger writes a `Hand steps:` line at step 5 (only steps of 2 or more typed commands that are not deliver steps 0-8), compares it at step 8 with the pull request merged just before, and skips a step that a decision row declined. Reviews 3 and 4 of the trigger: 2 MAJOR (own steps 0-8 matched every time; the line was written before the merge steps), then 1 MAJOR ("commands this skill does not name" was ambiguous); each was fixed.
