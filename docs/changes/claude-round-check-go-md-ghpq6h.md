MINOR

- Round standard items 3, 8 and 9 (round skill): go.md has all steps and a clickable link to each script in its step, and nothing that is not tested or not run. The last step of each round removes everything that the round made.
- `scripts/check_round.py`: fails when a script has no clickable link in a numbered step, when go.md has text about something that is not tested or not run, when the steps are only in `rounds/<name>/go.md`, and when the round has no clean-up line, no Clean-up result or no clean-up test.

A project must do this:

- Sync. Nothing fails until the next change of go.md or of a round file.
- In the next round: put the script link in its step, move the "not tested" rows to `docs/ROUND.md`, build the clean-up step, and name its test in the new slot `Clean-up test` of `.claude/skills/round/PROJECT.md`.
