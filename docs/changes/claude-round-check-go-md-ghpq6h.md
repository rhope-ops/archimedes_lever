MINOR

- Round standard (round skill): items 3 and 8 changed, items 9 to 13 new. The words of the Administrator are the measure of a round, each input is tested with the forms that people have, a skipped step never reads as PASSED, the round removes what it made, and a session that did not build the round reviews it before BUILD READY.
- `scripts/check_round.py`: fails when `docs/ROUND.md` has no quotes with their step and proof, no input forms with a test, or no current review line; when a stand-in takes only `/sites/` addresses; when go.md has an older round, the test table, the results template or a list of things that are not tested; when a script has no clickable link in its step; and when the round has no clean-up line, no clean-up test or no test of a skipped step.

A project must do this:

- Sync. Nothing fails until the next change of go.md, `docs/ROUND*.md`, `rounds/` or the round PROJECT.md. A new build ID or date in the page of an older round does not count.
- Correct a round PROJECT.md that tells you to keep finished rounds in go.md (Kanon: section 1 step 5 and section 5).
- In the next round: make `docs/ROUND.md` with the parts of items 3, 10, 11 and 13, put the script link in its step, build the clean-up step, and name the two tests in the slots `Clean-up test` and `Skip test` of `.claude/skills/round/PROJECT.md`.
