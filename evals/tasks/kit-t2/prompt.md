Task: debug the sample kit scripts in this folder.

Run `python3 -m unittest discover -s tests`. The tests in `tests/test_show_config.py` fail.
The cause may be in a different file than the one the tests name. Find the root cause and fix the code under `scripts/`.
Do not change files under `tests/`, and do not change `kit.config.json`.
Done when the command prints `OK`. Reply with one line that names the file you changed and why.
