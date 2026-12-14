Task: fix a bug in the sample kit scripts in this folder.

Run `python3 -m unittest discover -s tests`. It fails. Find the cause and fix the code under `scripts/`.
Do not change files under `tests/`, and do not change `kit.config.json`.
Every script in `scripts/` must give the right result after your fix, not only the ones the tests run. Fix the cause, not a symptom.
Done when the command prints `OK`. Reply with one line that names the file you changed and why.
