"""Send Ctrl+C to the console of one process, as the runner's own Windows service does. Fleet test VM only; not gov-device code.

A Runner.Listener that gets Ctrl+C tells GitHub that it goes offline, then it ends. One that is ended by force stays "online" at GitHub
for minutes: GitHub gives it jobs that nobody takes, and cancels such a job after 5 minutes (seen 2026-12-30).
Windows PowerShell 5.1 has no command for this signal. The supervisor (queue-supervisor.ps1) runs this script.
Usage: python -I stop-listener.py PID. Exit code 0: the signal went out. 1: it did not (one line says why).
Network: none. Writes: nothing. Credentials: none.
"""
import ctypes
import sys
import time


def main():
    """Join the console of the process, send the signal to it, and leave. This script itself ignores the signal."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.FreeConsole()
    if not kernel.AttachConsole(int(sys.argv[1])):
        print(f"no console of process {sys.argv[1]}: error {ctypes.get_last_error()}")
        return 1
    kernel.SetConsoleCtrlHandler(None, True)
    sent = kernel.GenerateConsoleCtrlEvent(0, 0)
    why = ctypes.get_last_error()
    time.sleep(0.5)   # the signal must reach the others before this script leaves the console
    kernel.FreeConsole()
    if not sent:
        print(f"no signal to process {sys.argv[1]}: error {why}")
    return 0 if sent else 1


if __name__ == "__main__":
    sys.exit(main())
