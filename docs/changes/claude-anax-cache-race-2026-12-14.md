PATCH
scripts/anax_stub.py: parallel check.sh steps ("app html build", "app ui checks", project checks) no longer download the
Anax files into one .anax-cache at the same time. Before it runs build, html or ui, the stub takes a lock on
.anax-cache/.fetch.lock, checks tools/anax_app.py and fetches every locked file with the tool's own fetch_locked, then
releases the lock and runs the step. The step then finds every file cached and replaces none, so Windows no longer stops
with "os.replace ... WinError 5". Each file is still checked by SHA-256: a wrong hash still fails and is not kept. With a
warm cache the lock adds about 10 ms to each step. A tool too old to have fetch_locked fetches in the step, as before.
The self-test (anax_stub.py --test) runs two fetches at once with a Windows-like os.replace and shows the race without
the lock and none with it.
A project must do nothing: the kit sync brings the new stub.
