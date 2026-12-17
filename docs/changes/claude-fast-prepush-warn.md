MINOR
Pre-push hook, "One writer per repo" (DEC 2026-12-16, the Administrator): when another open PR changes a file that the pushed branch changes (`scripts/writer_check.sh` exit 1), the hook prints the WARN line that names the other PR and one `pre-push: WARN:` line. The push goes on. Before, the hook stopped the push (exit 1). New self-test cases in `scripts/git-hooks/pre-push --test`.
Projects: no action. The kit sync updates the hook. Merge the older PR first, then merge main into the later branch.
