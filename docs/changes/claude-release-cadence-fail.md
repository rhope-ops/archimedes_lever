PATCH
`.github/workflows/release.yml`: the release cadence and fleet-test-record step fails the release again (continue-on-error removed; it was soft since 2026-12-08). `scripts/release_guard.py` now also fails when that step is soft again (self-test and unit test). The 20-hour cadence itself existed already (decision 14b, 2026-12-09). Projects: no action.
