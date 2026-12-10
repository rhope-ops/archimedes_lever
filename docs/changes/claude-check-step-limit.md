PATCH

`scripts/check.sh` now has one run-wide deadline: `CHECK_DEADLINE` seconds after the start (default 900; 0 turns it off).
Before, a stuck step made the run print nothing until the CI job limit (20 minutes) ended it.
Now, at the deadline, each step that has not finished is stopped and reported as `FAIL  <name>` with the line
`TIMEOUT: <name> was still running after <N> s (CHECK_DEADLINE)`. A step that was not yet started fails the same way.
The run ends with `CHECK FAIL`. A timed-out step is never a WARN or SKIP. `CHECK_SERIAL` and `CHECK_JOBS` work as before.
`scripts/check_sh_test.sh` has new cases for the deadline.

Projects: sync the kit. Nothing else to do.
