#!/usr/bin/env python3
"""Paste lane (the Administrator, 2026-12-07): run each built paste the way a work computer runs it, on this PC.

A paste is pasted into Windows PowerShell ISE and run with F5. F5 runs the whole pane text in memory as one script: no
file is run, so the execution policy is not involved. This lane does the same: it reads paste/*.txt and runs the text in
memory in Windows PowerShell 5.1. No -File, no policy flag, no change to this computer. Unit tests stay on the runner.

Safeguards (each run):
    NIPR name   The paste's own NIPR gate stops a computer whose full name lacks the NIPR label. The lane reads the
                label from the paste ($niprLabel = '...') and refuses to run when this computer's name has it (the
                paste would go on to install). A paste with no label is refused too.
    Temp home   The profile, AppData, OneDrive and temp folders of the child point at one new empty folder; a file
                written there fails the run.
    Dialogs     New-Object of a file or folder dialog returns a stub whose ShowDialog() gives "Cancel"; Read-Host gives
                "" and Get-Credential gives nothing. Each stub prints "PASTE-LANE STUB <what> CANCELLED".
    Windows     A watchdog looks for a visible window of the child or its child processes (a MessageBox, a form) every
                quarter second; one fails the run and ends the process tree.
A run passes when the paste exits 0, prints the gate line GATE_LINE (it stopped before writing anything), wrote no
file and opened no window.

Usage:
    python tests/paste_lane.py [--repo DIR] [--timeout 300]   run each paste/*.txt of the repo (default: this folder)
    python tests/paste_lane.py --test                         self-test of the refuse rules (starts no PowerShell)
    python tests/paste_lane.py --test --runs                  also run sample pastes (starts PowerShell; ask first)
Rule (the Administrator, 2026-12-08 00:00 CT): never open a window on the Administrator's desktop. Before any run that
can show UI, say in the project thread what will open and why, and wait for the Administrator's go.
Network: none (the paste stops at its gate before any sign-in).
Writes: one temporary folder per run (removed at the end).
Credentials: none.
Standard library only. The in-memory run uses a script block, which hard rule 5 bans outside tests/; this harness lives
in tests/ for that reason (the Administrator, 2026-12-07 23:57 CT).
"""
from __future__ import annotations

import argparse
import ctypes
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

# The line the Anax engine prints when its NIPR gate stops the paste (engine/ps/09-start.ps1).
GATE_LINE = "This application cannot be installed in your environment."
LABEL_RE = re.compile(r"^\s*\$niprLabel\s*=\s*'([^']+)'", re.MULTILINE)
HOME_VARS = ("USERPROFILE", "HOMEPATH", "LOCALAPPDATA", "APPDATA", "OneDrive", "OneDriveCommercial", "TEMP", "TMP")
CREATE_NO_WINDOW = 0x08000000  # the child gets no console window, so any visible window it has is real UI

# Loaded before the paste, in the same scope. Functions win over cmdlets of the same name, so these stubs answer
# every dialog and prompt with "cancelled". Other New-Object calls go to the real cmdlet.
PRELUDE = r"""
function global:New-Object {
  if ($args.Count -gt 0 -and [string]$args[0] -match '(FolderBrowserDialog|OpenFileDialog|SaveFileDialog)$') {
    Write-Host ('PASTE-LANE STUB ' + $Matches[1] + ' CANCELLED')
    $o = [pscustomobject]@{ SelectedPath = ''; FileName = ''; FileNames = @() }
    $o | Add-Member -MemberType ScriptMethod -Name ShowDialog -Value { 'Cancel' }
    $o | Add-Member -MemberType ScriptMethod -Name Dispose -Value { }
    return $o
  }
  Microsoft.PowerShell.Utility\New-Object @args
}
function global:Read-Host { Write-Host 'PASTE-LANE STUB Read-Host CANCELLED'; return '' }
function global:Get-Credential { Write-Host 'PASTE-LANE STUB Get-Credential CANCELLED'; return $null }
$global:ErrorView = 'NormalView'
"""
# The ISE F5 equivalent: the whole text as one script block, dot-sourced, as F5 runs an unsaved pane.
LOADER = ". ([scriptblock]::Create([System.IO.File]::ReadAllText($env:PASTE_LANE_FILE)))"


def nipr_label(text: str) -> str:
    """Return the paste's NIPR domain label ($niprLabel = '...'), or "" when it has none."""
    m = LABEL_RE.search(text)
    return m.group(1).strip().lower() if m else ""


def own_names() -> list[str]:
    """This computer's full names, lower case: the socket name and COMPUTERNAME + USERDNSDOMAIN (the engine reads the
    host and domain names; either source having the label is enough to refuse)."""
    names = [socket.getfqdn()]
    comp, dom = os.environ.get("COMPUTERNAME", ""), os.environ.get("USERDNSDOMAIN", "")
    if comp and dom:
        names.append(comp + "." + dom)
    return [("." + n.strip().lower() + ".") for n in names if n.strip()]


def refuse_reason(text: str, names: list[str]) -> str:
    """Why this paste must not run here ("" when it may).

    Args:
        text: the paste text.
        names: this computer's full names from own_names().

    Returns:
        A reason, or "".
    """
    label = nipr_label(text)
    if not label:
        return "no $niprLabel in the paste (no NIPR gate to stop it)"
    if any(label in n for n in names):
        return "this computer's name has the NIPR label; the paste would install"
    return ""


def _descendants(root_pid: int) -> set[int]:
    """The process ids of root_pid and every process below it (Windows tool-help snapshot).

    Args:
        root_pid: the child PowerShell process id.

    Returns:
        The set of process ids, root_pid included.
    """

    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong), ("th32ProcessID", ctypes.c_ulong),
                    ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", ctypes.c_ulong),
                    ("cntThreads", ctypes.c_ulong), ("th32ParentProcessID", ctypes.c_ulong),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", ctypes.c_ulong), ("szExeFile", ctypes.c_char * 260)]

    k32 = ctypes.windll.kernel32
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    parent: dict[int, int] = {}
    entry = Entry()
    entry.dwSize = ctypes.sizeof(Entry)
    ok = k32.Process32First(snap, ctypes.byref(entry))
    while ok:
        parent[entry.th32ProcessID] = entry.th32ParentProcessID
        ok = k32.Process32Next(snap, ctypes.byref(entry))
    k32.CloseHandle(snap)
    found = {root_pid}
    grew = True
    while grew:
        grew = False
        for pid, ppid in parent.items():
            if ppid in found and pid not in found:
                found.add(pid)
                grew = True
    return found


def visible_window_of(pids: set[int]) -> str:
    """Find a visible top-level window owned by one of pids.

    Args:
        pids: process ids to watch.

    Returns:
        The first such window's title ("(no title)" when blank), or "" when none.
    """
    user32 = ctypes.windll.user32
    hits: list[str] = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def check(hwnd, _):
        """EnumWindows callback: note a visible window of a watched process; True keeps the walk going."""
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, buf, 256)
            hits.append(buf.value or "(no title)")
        return True

    user32.EnumWindows(proc(check), 0)
    return hits[0] if hits else ""


def run_paste(path: pathlib.Path, timeout: int, names: list[str] | None = None) -> tuple[bool, str]:
    """Run one paste in memory in Windows PowerShell 5.1 with the safeguards.

    Args:
        path: the paste file.
        timeout: seconds before the run is ended and fails.
        names: this computer's names (default own_names(); the self-test passes its own).

    Returns:
        (passed, one-line result).
    """
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    why = refuse_reason(text, own_names() if names is None else names)
    if why:
        return False, f"REFUSED {path.name}: {why}"
    home = pathlib.Path(tempfile.mkdtemp(prefix="paste-lane-"))
    env = dict(os.environ, PASTE_LANE_FILE=str(path.resolve()))
    for var in HOME_VARS:
        env[var] = str(home)
    cmd = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", PRELUDE + "\n" + LOADER + "\nexit 0"]
    start = time.time()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, env=env,
                            creationflags=CREATE_NO_WINDOW)
    window = ""
    try:
        while proc.poll() is None:
            if time.time() - start > timeout:
                window = window or f"timeout after {timeout} s"
                break
            window = visible_window_of(_descendants(proc.pid))
            if window:
                break
            time.sleep(0.25)
        if proc.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        out, err = proc.communicate(timeout=30)
        written = [p for p in home.rglob("*") if p.is_file()]
    finally:
        shutil.rmtree(home, ignore_errors=True)
    out_s = out.decode("utf-8", "replace")
    err_s = err.decode("utf-8", "replace").strip()
    stubs = sorted(set(re.findall(r"PASTE-LANE STUB (\S+) CANCELLED", out_s)))
    took = f"{time.time() - start:.0f} s"
    note = f" (stubs: {', '.join(stubs)})" if stubs else ""
    if window:
        return False, f"FAIL {path.name}: a window opened or the run hung: {window}{note}"
    if written:
        return False, f"FAIL {path.name}: wrote {len(written)} file(s), first {written[0].relative_to(home)}{note}"
    if proc.returncode != 0 or err_s:
        first = err_s.splitlines()[0] if err_s else f"exit code {proc.returncode}"
        return False, f"FAIL {path.name}: {first}{note}"
    if GATE_LINE not in out_s:
        return False, f"FAIL {path.name}: the gate line was not printed{note}"
    return True, f"PASS {path.name}: stopped at the NIPR gate in {took}, no file, no window{note}"


def main(argv: list[str]) -> int:
    """Run the lane, or the self-test.

    Args:
        argv: the command-line arguments.

    Returns:
        Exit code 0 when every paste passes, else 1.
    """
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--runs", action="store_true", help="with --test: also run the sample pastes")
    args = ap.parse_args(argv)
    if args.test:
        return self_test(args.runs)
    if not shutil.which("powershell.exe"):
        print("SKIP paste lane: no powershell.exe (Windows only)")
        return 0
    pastes = sorted(pathlib.Path(args.repo).glob("paste/*.txt"))
    if not pastes:
        print("SKIP paste lane: no paste/*.txt")
        return 0
    fails = 0
    for path in pastes:
        ok, line = run_paste(path, args.timeout)
        fails += not ok
        print(line)
    print(f"PASTE LANE {'PASS' if not fails else 'FAIL'} {len(pastes) - fails}/{len(pastes)}")
    return 1 if fails else 0


def self_test(with_runs: bool = False) -> int:
    """Self-test: the refuse rules always (no PowerShell); the sample paste runs only with --runs.

    Args:
        with_runs: also run the sample pastes (starts Windows PowerShell; ask first).

    Returns:
        Exit code 0 when every case passes, else 1.
    """
    lab = "$niprLabel = '.lane-test.'\n"
    checks = [
        ("label read", nipr_label(lab) == ".lane-test."),
        ("no label refused", bool(refuse_reason("Write-Host x\n", [".pc.home."]))),
        ("NIPR name refused", bool(refuse_reason(lab, [".pc.lane-test.mil."]))),
        ("other name allowed", refuse_reason(lab, [".pc.home."]) == ""),
    ]
    # The sample runs start PowerShell, so they run only with --runs, after the Administrator's go in the thread.
    # None of them shows UI: there is no window case (the Administrator, 2026-12-08: never open a window).
    runs = with_runs and shutil.which("powershell.exe") is not None and os.name == "nt"
    if runs:
        gate = lab + f"Write-Host '{GATE_LINE}'\n"
        cases = {
            "gate.txt": (gate, "PASS"),
            "writes.txt": (lab + "Set-Content -Path (Join-Path $env:LOCALAPPDATA 'x.txt') -Value 1\n" + gate, "wrote"),
            "dialog.txt": (lab + "$d = New-Object System.Windows.Forms.FolderBrowserDialog\n"
                           "if ($d.ShowDialog() -ne 'Cancel') { exit 1 }\n" + gate, "stubs: FolderBrowserDialog"),
            "multiline.txt": (lab + "$b = {\n  Write-Host 'in block'\n}\n. $b\n" + gate, "PASS"),
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, (body, want) in cases.items():
                p = pathlib.Path(tmp) / name
                p.write_text(body, encoding="utf-8")
                _, line = run_paste(p, 60, names=[".pc.home."])
                checks.append((f"run {name} -> {want}", want in line))
                if want not in line:
                    print("     got:", line)
    fails = 0
    for label, ok in checks:
        fails += not ok
        print(("ok   " if ok else "FAIL ") + label)
    if not runs:
        print("SKIP paste lane sample runs (--runs on Windows, only after the Administrator's go)")
    print("PASTE LANE TEST PASS" if not fails else "PASTE LANE TEST FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
