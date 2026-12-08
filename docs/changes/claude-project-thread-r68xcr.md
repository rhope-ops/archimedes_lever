PATCH
Blocker audit, last kit item (row 28, 2026-12-08 audit, approved 26-12-07 20:36 CT): FG-LESSON (a lesson bullet with no Check field) now prints WARN and never fails the fleet guard, the pre-commit hook or the lane. All other fleet guard rules still block.
The other 38 trivial blockers were already softened or removed by commit 72d131f and the app check.local.sh edits; the audit rows 47-49 (rulesets) are not files and are not in this change.
A project must do nothing. It gets this with the next kit sync (1.8.1).
