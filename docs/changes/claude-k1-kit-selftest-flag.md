PATCH
scripts/check.sh: new flag --kit-self-test runs the kit-only self-tests (kit_config, workflow_pins; present only with kit.config.json) even when their files did not change. Without the flag nothing changes, and a project repo, which has no kit.config.json, never runs them.
Not changed: the check.yml template already has a concurrency group with cancel-in-progress. A paths-ignore on the required "checks" workflow would leave a docs-only pull request waiting for a check that never starts, so it is not added.
