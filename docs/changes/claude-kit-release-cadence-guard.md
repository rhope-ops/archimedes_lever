MINOR
Release guard: `scripts/release_guard.py --tag vX.Y.Z` refuses a release when another `vX.Y.Z` tag at version 1.7.0 or higher was created less than 20 hours before it (no exemption, a revert PATCH too), and unless `docs/releases/<version>-fleet-test.json` at the tagged commit shows all 8 apps "pass" with `commit_tested` equal to the tagged commit or its parent (schema: `docs/releases/fleet-test.schema.json`). Tests: `scripts/release_guard_test.py`, run by the kit CLI tests in `scripts/check.sh`.
A project must do nothing. The kit release PR must add the fleet test record.
