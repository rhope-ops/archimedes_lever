# Plan: find the script files of an older round in a bundle

Status: done (check (m), PR #660)

Problem: item 14 of the round skill says that a new round replaces the old one, with its code. `scripts/check_round.py` (m) finds rows, steps and file names with another round number. It must also find a script file that only an old round used. Three reviews found a MAJOR in this part: the build writes each file name in more places than the first code knew (the note above the file, `$known`, the help of the file, the contents table, the clean-up lists, and a data file with the next bundle).

Designs:

1. Only rows, steps and numbers. No false alarm, but `Kanon-T29-signin-r5.ps1` stays when its steps go. This does not do what the rule says.
2. Search each name in the whole text, and take out the known places. Small, but each new place of the build makes the check blind with no sign. This failed two times.
3. Follow the use. Start at the engine text and the steps in use, then read only the files that these name. The own text of a file never counts. A place of the build that the check does not know can still hide a file, so the self-test builds its bundle in the form of the real build, and a test plants an old file in it.

Choice: 3. It also finds old files that name only each other.

What can go wrong:

- A file that a script loads with a name that it makes while it runs is a false alarm. The finding says "no caller found in this script", and the skill says to look for a caller first. A pattern such as `Archon.*.ps1` and a name with no ending count as use.
- A new form of the bundle. The check then finds too little, not too much.

Test: `scripts/check_round.py --test`; the real bundles of 26-12-30: Archon, Schima and Anax R05 0 files, Kanon 5, Ion 1; an old file planted in the real Anax bundle is found.
