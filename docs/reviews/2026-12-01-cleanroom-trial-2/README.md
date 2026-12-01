# Clean-room rebuild trial 2: Anax milhosts (2026-12-01)

A record of a method trial. It is not a rule and not a skill. Trial 1: `docs/reviews/2026-12-01-cleanroom-trial/`.

## Target

rhope-ops/anax commit `9a6b53f`, `scripts/check_content_milhosts.py`: the linear-time finder `milhosts(line)` for the pattern `MILHOST`, part of the Anax content check. The pattern is the contract (Anax decision 2A, 2026-11-16). The finder exists only for speed, because the plain pattern took 17.6 s on a 40,000-character run.

## Method

1. The contract (`contract.md`) holds the pattern, the required output (the same spans as `MILHOST.finditer`) and the speed target. It was frozen before the builders started.
2. 3 agents built a finder from the contract only, each with a different design angle: A was a single pass, B used end anchors, C used bounded regexes per run. 1 agent wrote 245 adversarial inputs and 6 long lines from the contract only.
3. The held-out test was Anax `check_content_test_milhosts.py`: 12 edge cases, 2,000 random lines and the speed lines, 25 checks in total. The fallback case tests internals of the old design, so it was not run. The 4 `expect()` lines test the whole scanner, so they were not run either.
4. Scoring was done by script: exact spans against `MILHOST.finditer` on every input, plus a 200,000-line random fuzz (seed 20261201) of all 4 versions against the pattern.

## Results (`report.json`)

| Version | Lines | Differences (245 inputs + 200,000 fuzz lines) | Held-out | Slowest long line |
|---|---|---|---|---|
| Old | 153 | 0 | 25/25 | 0.060 s |
| A | 133 | 0 | 25/25 | 0.021 s |
| B | 134 | 0 | 25/25 | 0.091 s |
| C | 133 | 0 | 25/25 | 0.080 s |

- The trial found nothing. The old finder already has strong tests: random lines, edge cases and timing.
- Lesson for the method: it pays off where tests are thin. Trial 1 found a gap in a function that had only hand-written examples.

## Checks and limits

- Clean room: 0 of 24 builder tool calls touched held-out code, the repo or the network. A word search flagged 3 calls; all 3 are false positives ("overlapping" contains "ping ").
- `inputs.json` holds 244 of the 245 inputs. 1 input is left out of this copy because its invented address is not on an example domain, which the kit content check blocks.
- Python 3 on Linux only. The rebuild code is not in the repo; it is in the Administrator's Drive folder Rhope/Tests.
