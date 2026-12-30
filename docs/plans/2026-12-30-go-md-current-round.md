# Plan: go.md always shows the current round, and a correction lands fast (2026-12-30)

Status: in work
Problem: on 2026-12-29 Ion's Round 16 was on main, but go.md said "You have no test round to do now." The person starts each round from go.md. Two causes:
1. `scripts/check_round.py` compares go.md only with `docs/ROUND.md`. Ion had its steps in `docs/ROUND-16.md`, so the check printed ROUND PASS on both merges (ion 028583d, d319597). Ion's own test and handoff said that go.md holds the normal scan.
2. `scripts/docs_only.sh` starts a full run when a PowerShell file names go.md. It does in ion, archon and kanon, also when the name is only in a help text. A one-file correction then waits for all Windows tests.

Designs, round check (simplest first):
1. Only a rule in the round skill. Not enough: nothing stops a merge.
2. New rule (f) in `check_round.py`: compare go.md with each round file of the repo (number, build, steps). Chosen.
3. One round manifest for the fleet. Rejected: a new file format in 5 apps.

Designs, short path (simplest first):
1. GitHub path filters. Rejected: a required check that does not start stays "Expected", and the pull request cannot merge.
2. go.md alone is "docs only" in the detector that exists (`docs_only.sh`). The jobs start, report under their names, and leave out the heavy steps. Chosen.

What can go wrong:
- A test that reads go.md does not run in ps51. The docs mode of each app runs its own tests of go.md (ion: GoMd.Tests.ps1; archon: test_generate_form; anax: round_ids_test; schima: check_go_build.py). Not covered: one assert in archon `tests/ps/Slow-RoundR18Mail.ps1` and one in schima `tests/test_wave1c_studio_ui.py`; they run on the next change of code.
- A pull request slips code through: the detector is the copy of the pull-request base, it compares with the merge base, and it accepts only the one normal file go.md. A link, a deleted go.md or one more file gives a full run.
- An app has an old go.md at the kit sync: the check starts only when a round file changes.
- Ion's app bundle has its own round number (R112): the check reads only `rounds/` and the files that `PROJECT.md` names.

- The check cannot see 2 faults: a new header and build above the old steps, and an Anax guide with no round number in its title. The author finds them: step 4 of "Release a round".

Review (fresh, 2026-12-30): MAJOR 2, MINOR 3. Corrected: a closed round in ion failed the check; a new archon test lost its guard and started itself again. The 3 MINOR are limits above. Second fresh review of the corrections and of the ion part: MAJOR 0, MINOR 2, both corrected.

Test: 26 new cases in `check_round.py --test`, 6 in `docs_only_ci_test.py`, and the shipped check on the real merges: ion 028583d and d319597 FAIL, main of archon, anax, kanon and schima PASS.

Order: this pull request, a kit release (MINOR), the sync of each app, and the small change of `scripts/check.local.sh` in ion, archon and anax. Lane B: the short path is a weaker guard, and the skill text needs the Administrator's yes.
