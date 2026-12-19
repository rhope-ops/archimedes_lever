# Python on the gov device (hard rule 6)

Gov-device code may use Python only in this way:

1. **Version.** Python 3.12 or later that is already on the computer. The launcher checks the version before it sends code. Code never installs Python or a package. Exception: Ion's user-confirmed winget offer (Ion AGENTS.md "Python speed-up").
2. **Find.** Start `pythonw.exe` by its bare name or through `py -3.x` (Windows finds it), or from `%LOCALAPPDATA%\Programs\Python\Python3NN\pythonw.exe`. Code does not read PATH or the registry itself.
3. **Start.** `pythonw.exe -I`, with the code sent on standard input. A short `-c` loader may read that code from standard input and run it (for example `-I -c "import sys;exec(sys.stdin.buffer.readline())"`); it may drop a UTF-8 BOM first, and it holds no other code. Never write a `.py` file. `pythonw.exe` has no console, so no hidden-window option is needed.
4. **Code.** Standard library only. Never import `subprocess`, `socket`, `urllib`, `http`, `ssl`, `ctypes`, `winreg`, `ensurepip` or `pip`. `multiprocessing` is allowed for worker processes of the same code.
5. **Files.** Python reads only the files the app gives it and writes no file. Results go back on standard output.
6. **Network.** None.
7. **Fallback.** Each feature falls back to Windows PowerShell 5.1, or shows "This needs Python 3.12 or later." on screen.
