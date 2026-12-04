MINOR
- `scripts/token_log.py` also writes `steps/<session id>.steps` to the log branch: the session's shell steps in order, cut to program and subcommand by `scripts/skill_use.py` (no arguments, paths or text). `skill_use.py` joins the self-update files (`UPDATE_FILES`).
- `scripts/skill_use.py --repeats` reads these `.steps` files, so the repeat report no longer needs `list_events` reads of past sessions (wave 4 cost note).
- Self-tests: `case_steps` in `scripts/token_log_test.py`; a `.steps` file in the `skill_use.py` repeats test.

Projects: nothing (the token log is kit only; the installed hook takes it at its next self-update after a release).
