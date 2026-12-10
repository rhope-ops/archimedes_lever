MINOR
Apps pin the kit minor tag `vX.Y` (for example `@v1.13`); the patch tag `vX.Y.Z` stays the exact tested record (the Administrator, 2026-12-10).
- `kit.config.json` `kit_tag` and the 8 caller templates pin `v1.13`. `scripts/workflow_pins.py` refuses a patch `kit_tag` (PIN-TAG); `scripts/drift.py` counts a kit `@vX.Y` pin as pinned.
- `release.yml` also runs when a release pull request merges (`KIT_VERSION` or a fleet test record changes on `main`): it checks the fleet record (no skip), runs the full checks, makes `vX.Y.Z` and its release, then moves `vX.Y` to the same commit. It never moves `vX.Y` back to an older patch. The manual run stays as a fallback.
- `scripts/release_guard.py`: the 20-hour cadence is removed; the fleet test record stays a hard gate, and the step still may not get `continue-on-error`.
- deliver skill "Release": one release train a day; no kit release for an engine-only change; nobody pushes a tag by hand.
MINOR because the pin form and the release steps change for every app (no rule is removed that a project follows; the cadence was a kit-only gate).
What a project must do: take the next kit sync. It changes each caller's pin from `@vX.Y.Z` to `@vX.Y` and relocks. After that, patch releases reach the app with no sync pull request; a new minor (`v1.14`) still needs one sync.
