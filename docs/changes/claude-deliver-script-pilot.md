MINOR
- `scripts/deliver.py` (kit only, pilot of audit wave 5): `status` (deliver step 0), `commit --message-file FILE PATH...` (step 1), `merge N` (steps 5-6: refuses a pull request text with no `Review:` or `Hand steps:` line, merges with a merge commit pinned to the head, verifies on origin/main). Self-test in `scripts/deliver_test.py`, run by `scripts/check.sh`.
- `.claude/skills/deliver/SKILL.md`: one paragraph above the steps points to the script where it exists.
- `docs/plans/2026-12-04-deliver-script-pilot.md`: the method and the "before" numbers; the "after" numbers come from the next 3 deliveries that use it.

Projects: nothing. The script stays in the kit (`sync_baseline.KIT_ONLY_FILES`) until the pilot decides.
