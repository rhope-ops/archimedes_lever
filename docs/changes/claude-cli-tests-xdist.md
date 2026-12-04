PATCH
scripts/check.sh: the kit-only command-line tests (sync, bootstrap, lock, drift) run in parallel with pytest-xdist when it is installed (full lane 47 s to 30 s on 4 cores); without it they run serially with unittest, as before. The kit's check workflow installs pytest 9.1.1 and pytest-xdist 3.8.0.
A project must do nothing. A sync brings the new check.sh and check.yml: in a project the cli_tests line does not run (scripts/sync_test.py is kit-only), and check.yml installs two small test packages that the project does not use.
