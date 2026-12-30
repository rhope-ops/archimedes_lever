MINOR

- Round standard (round skill): item 14 is new, word for word as the Administrator approved it on 2026-12-30: one round is one row in the script, and the script holds only the current round.
- `scripts/check_round.py` (m): fails when a script of the round has more than one row that is not for an installation of the app, when no row has the number of the round, and when a part of another round stays: a row or a file with its number, a step that no row uses, or a script file that nothing in use names. Round R05 of Anax may have its 2 rows, one time.
- `scripts/check_round.py` (n): fails when the new slot `Resume test` names no test that the `ps51` job starts. The test stops the round and pastes the script again. `scripts/check_round.py --resume` reads the result for this build from GitHub; it must print `RESUME PASS` before BUILD READY.
- `scripts/git-hooks/pre-push`: a push of a branch now also runs the text checks (code standard, docs links, plain text). A finding stops the push, so no job starts in the test VM. A pushed file whose work copy has a change that is not committed also stops the push. The checks take less than 45 seconds in each app. On 2026-12-30 two pushes (Ion and Anax) lost a VM run to such a finding; the new checks find all of these on the same two commits.

A project must do this:

- In the next round: name the test in the slot `Resume test` of `.claude/skills/round/PROJECT.md`. Its last line is `<NAME> pass=<N> fail=<M>`.
- Archon: make one row of the 3 rows of Round R19, and take the other test rows out of the round script.
- Kanon: before the next round, take out the 15 steps that no row uses. Look for a caller of the 5 script files that nothing in use names (`Kanon-T29-signin-r5.ps1`, the two `T31` files, `T32`, `T33`). Make `Kanon flow zip` a part of the app or of the round.
- Ion: before the next round, look for a caller of `ScriptPersist.psm1` in `paste/Ion.txt` (nothing in use names it).
- Ion: the test `test_round_page_passes_the_round_gate` of `scripts/build_paste_test.py` gives the page of the ended Round 16 to the round check as an open round. Change that test in the sync pull request (it fails since kit 3.2.0).
