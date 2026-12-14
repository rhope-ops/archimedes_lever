PATCH
check.sh now fills .anax-cache once, alone, before it starts the app steps ("app html build", "app ui checks") and the
project checks in parallel. Before, each step downloaded the Anax files into the same .anax-cache at the same time, and
on Windows os.replace failed with WinError 5 (a file another step had open). The new kit script scripts/anax_warm.py
checks tools/anax_app.py through scripts/anax_stub.py, then fetches every locked file with the tool's own fetch_locked;
each file is still checked by SHA-256 and a wrong file is not kept. The steps then find every file cached and replace
none. With a warm cache this takes about 0.1 s. When the warm-up fails, each step fetches again and reports the FAIL
itself, as before: no check is skipped. Its self-test (anax_warm.py --test) reproduces the race with a Windows-like
os.replace and shows that the steps after the warm-up do not race. The stub itself is unchanged (its 220-line limit).
A project must do nothing: the kit sync brings scripts/anax_warm.py and the new check.sh.
