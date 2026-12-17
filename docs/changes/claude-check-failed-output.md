PATCH
scripts/check.sh shows the last 200 lines of a failed step (before: 25), and every FAIL line above them, with a note of how many lines it left out. The cause of a failure that comes and goes now stays in the CI log. A soft WARN step still shows 25 lines; a PASS step still shows one line. What passes or fails does not change. Projects: nothing to do; the change comes with the kit sync.
