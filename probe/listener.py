"""Stands in for a console program that says goodbye to its server when it gets Ctrl+C."""
import getpass
import os
import time


def say(text):
    """Add one line to the log."""
    with open(r"C:\probe\log.txt", "a", encoding="ascii") as log:
        log.write(f"{time.strftime('%H:%M:%S')} {text}\n")


say(f"start as {getpass.getuser()}")
with open(r"C:\probe\pid.txt", "w", encoding="ascii") as out:
    out.write(str(os.getpid()))
try:
    for _ in range(120):
        time.sleep(1)
    say("no signal")
except KeyboardInterrupt:
    time.sleep(2)
    say("clean end")
