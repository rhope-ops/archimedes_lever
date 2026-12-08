#!/usr/bin/env python3
"""Run the shared list tests of the app shell (CSV, search, sort, pages, remembered view, states, bulk preview, diagnostics).

Usage:
    python3 scripts/shell_lists_test.py --test    # prints SHELL LISTS TEST PASS or the failed lines
Inputs: docs/templates/app-shell/shell-runtime.js and scripts/shell_lists_test.js (Node.js runs it on a fake page).
Outputs: one line per check; exit 0 on pass, 1 on failure; a SKIP line and exit 0 when Node.js is missing.
Standard library only.
Prevents: a shell change that breaks list states, view memory, CSV formula guard, bulk confirm or diagnostics scrubbing,
    and a non-ASCII byte in a shell file (apps build their HTML and pastes from it; the fleet guard FG-ASCII refuses it).
Network: none.
Writes: none.
Credentials: none.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNTIME = ROOT / "docs/templates/app-shell/shell-runtime.js"
TEST_JS = pathlib.Path(__file__).resolve().parent / "shell_lists_test.js"


def main(argv: list[str]) -> int:
    """Run the Node.js test on the runtime file and print its result.

    Args:
        argv: command-line words; --test is the only mode.

    Returns:
        0 on pass or SKIP, 1 on failure, 2 on bad usage.
    """
    if argv != ["--test"]:
        print(__doc__.splitlines()[0])
        return 2
    bad = [f"{f.relative_to(ROOT)}:{n}" for f in sorted(RUNTIME.parent.glob("shell-*")) if f.is_file()
           for n, line in enumerate(f.read_bytes().split(b"\n"), 1) if any(b > 127 for b in line)]
    if bad:
        print("FAIL non-ASCII byte in a shell file (write it as an escape, for example '\\uFEFF'): " + ", ".join(bad))
        return 1
    node = shutil.which("node")
    if not node:
        print("SKIP shell lists test: Node.js is missing")
        return 0
    run = subprocess.run([node, str(TEST_JS), str(RUNTIME)], capture_output=True, text=True, check=False, timeout=120)
    out = run.stdout + run.stderr
    print(out, end="" if out.endswith("\n") else "\n")
    return 0 if run.returncode == 0 and "SHELL LISTS TEST PASS" in out else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
