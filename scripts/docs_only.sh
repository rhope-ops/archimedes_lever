#!/usr/bin/env bash
# The one docs-only detector of the pull-request workflows (plan docs/plans/2026-12-17-simple-fleet-checks.md, PR 3).
# Prints "true" when every changed file is a .md under docs/ or .agents/rules/, an image (png, jpg, gif, webp) under
# docs/, or README.md, LICENSE or go.md at the root, and none is under docs/brand, docs/account-skills, docs/templates or
# docs/rules; else "false". Fail safe: no files or a git error prints "false".
# The workflows run the copy from the pull-request base (the kit commit of the base .check.lock, else the base commit),
# never the copy in the pull request. scripts/check.sh holds the same rule for local runs (docs_only_ci_test.py checks it).
# Usage: bash docs_only.sh BASE HEAD   (the files of git diff BASE...HEAD; the file list goes to stderr)
# Prevents: a pull request that changes code or rule files and still skips the heavy CI steps.
# Network: none. Writes: nothing. Credentials: none.
set -uo pipefail
if [ $# -ne 2 ] || [ -z "$1" ] || [ -z "$2" ]; then echo "usage: docs_only.sh BASE HEAD" >&2; echo false; exit 0; fi
if ! files="$(git diff --name-only --no-renames "$1...$2")" || [ -z "$files" ]; then echo false; exit 0; fi
printf '  %s\n' "$files" >&2
if ! grep -Evq '^((docs/|\.agents/rules/).*\.md|docs/.*\.(png|jpe?g|gif|webp)|README\.md|LICENSE|go\.md)$' <<<"$files" \
   && ! grep -Eq '^docs/(brand|account-skills|templates|rules)/' <<<"$files"; then echo true; else echo false; fi
