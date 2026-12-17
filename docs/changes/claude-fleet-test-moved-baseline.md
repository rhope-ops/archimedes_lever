PATCH
scripts/fleet_test.sh: the baseline lane runs the baseline kit's sync through scripts/fleet_base_sync.py, which leaves out each file that the candidate kit lists as moved (MOVED_FILES) and that the app owns (in the app, not in its .check.lock). Before, the v2.1.0 sync stopped on anax's own docs/standards/app-ui-standard.md and app-layout-rules.md, and the fleet test failed anax as "no valid baseline". Every other reason for a baseline sync to stop still fails the app. Plan: docs/plans/2026-12-17-fleet-test-moved-baseline.md.
Apps do nothing.
