PATCH
scripts/check.sh: the kit-only command-line tests (sync, bootstrap, lock, drift) run in parallel with pytest-xdist when it is installed (full lane 48 s to 32 s on 4 cores); without it they run serially with unittest, as before. The kit's check and release workflows install pytest 9.1.1 and pytest-xdist 3.8.0.
A project must do nothing: these tests are kit-only.
