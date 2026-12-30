# Plan: the page of a round and its clean-up (2026-12-30)

Problem: Anax Round R04 had no link to the script in go.md, its steps were in a second file, and go.md had a table of files that nobody runs. Rounds of Ion, Archon and Schima leave test items that the person deletes by hand. The kit caused a part of it: round standard item 3 put the "not tested this round" rows in go.md, and the gate accepted a link to a guide.

Designs, simplest first:

1. Skill text only. The last faults came from text that a session did not follow. Not enough.
2. Skill text, and a gate that reads the page and asks for the clean-up line, its result and its test. No engine change.
3. The Anax engine records and removes the items of each round. Best for the apps, but it needs an engine release and a change in each step script.

Choice: 2 now. Design 3 can come later: the engine already has the `MADE <kind>: <name>` line, and design 2 uses the same idea.

What can go wrong:

- The gate cannot see that the clean-up finds each item. The skill says so. The named test proves it on a stand-in. The closing line of the round proves it on the real site.
- A clean-up removes an item of the person. The rule: record before the item is made, remove only recorded items, and the test has items of the person that must stay.
- Rounds that install an app remove it at the end when it was not there before. The next round installs it again.
- Each app needs work before its next round can merge.

Test: `scripts/check_round.py --test`, 19 new cases. On the main branches of the five apps, the gate names each fault that a person found.
