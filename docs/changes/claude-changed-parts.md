MINOR
A small change runs only the PowerShell tests of its parts (the Administrator, 2026-12-30). An app without a list runs all tests, as before.
- `tests/parts.gitattributes` in an app: `path part=<names>`. `scripts/docs_only.sh --parts` reads it from the base, and `reusable-ps51.yml` gives the answer to the suites as `CHECK_PARTS`. "full" for a file with no line, the kit, the engine, the workflows, the list, a new version of an open round, a re-run and a run at night.
- `scripts/kit round_ready`: says if every test ran, green, on the exact files of main. Run it before you call a round ready.
- The template `main-checks.yml` no longer skips a night after a pull request when the app has a list.
A project that wants it: take the new `main-checks.yml`, write the list, and let the test runner read `CHECK_PARTS`. Other projects do nothing.
