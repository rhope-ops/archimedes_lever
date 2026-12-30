# Plan: a round does what was asked for (2026-12-30)

Status: done (PR #658, kit 3.2.0)

Problem: Anax Round R04 had to test an update from Teams. It put its files in a folder outside every channel, and the site card refused the address of a Teams site. Each check was green. They compare our work with our own work: the page with the build, the build with its tests. Nothing compares the round with what the Administrator asked for. The stand-in site had the same wrong rule as the app, so the tests agreed with the fault. An audit of 5 rounds on main (2026-12-30) found the same causes: no rule for the inputs, for the clean-up, or for a skipped step that reads as PASSED. Item 3 of the round standard itself put the "not tested" rows on the page.

Designs, simplest first:

1. Skill text only. The last faults came from text that a session did not follow. Not enough.
2. Skill text, and a gate for each part that a script can decide: the quotes with their step and proof, the forms of each input, the page, the clean-up, a test of a skipped step, and the review by another session with its commit. No engine change.
3. A second program that reads the messages of the Administrator and makes the list of requests. It needs access to the chat, and a wrong list looks complete.

Choice: 2. The faults of the engine (the site card, the first line after a skip) go to Anax.

What can go wrong:

- The gate cannot see that a step does what its quote says, or who wrote the review line. The skill says so. The review by another session is for the first one.
- A quote is left out. The reviewer gets the messages, not our list only.
- The gate cannot see that the clean-up finds each item. The skill says so. The named test proves it on a stand-in. The closing line of the round proves it on the real site.
- A clean-up removes an item of the person. The rule: record before the item is made, remove only recorded items, and the test has items of the person that must stay.
- Rounds that install an app remove it at the end when it was not there before. The next round installs it again.
- Each app needs work before its next round can merge.

Test: `scripts/check_round.py --test`. The gate fails on Anax R04 and Archon R19 of main, for the faults that the audit found, and passes on the corrected rounds. The gate runs for a changed page only, so an app with no open round stays green.
