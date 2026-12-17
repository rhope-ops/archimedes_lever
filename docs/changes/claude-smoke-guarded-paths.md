PATCH
scripts/release_smoke.py: the hook path scan leaves out a path that the same hook command guards with "[ ! -f P ] ||" or "[ -f P ] &&" for that same path (bash skips the call when the file is missing). Before, the smoke failed on scripts/ag_setup.sh and scripts/first_use_check.py in .agents/hooks.json, which have that guard. Self-tests for both forms and for an unguarded path.
Apps do nothing.
