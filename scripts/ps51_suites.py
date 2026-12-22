#!/usr/bin/env python3
"""List the PowerShell suites that the ps51 job runs, and fail when a suite has no run on Windows PowerShell 5.1.

Prevents: a PowerShell test that runs only on PowerShell 7 (the gov computer has 5.1 only), and a test that no job runs.
Rule (docs/rules/powershell-tests.md): in CI each PowerShell suite runs once, on Windows PowerShell 5.1, in the ps51 job.
A run of pwsh 7 on Linux is a quick look and no proof.
The ps51 job (reusable-ps51.yml) runs: <test_dir>/Test-*.ps1, the smoke script, and each line of tests/ps51_suites.txt:
  tests/x.ps1 ARG ...                      one more suite with its arguments
  by: .github/workflows/w.yml tests/*_unit.ps1   another workflow of this repo runs these on powershell.exe on each pull request
  runs: tests/Run-Tests.ps1 tests/*.Tests.ps1    a suite that finds its test files by a pattern; its text holds the file part of it
  not-a-test: tests/x.ps1 <reason>         a tool or a timer; the reason is 2 words or more
Findings:
  PS51-NO-RUN   a tracked tests/**/*.ps1 file that nothing above runs, and that no such suite names (a helper is named by its suite)
  PS51-EXE      a line of a test program (.py, .js) starts pwsh by its name: on Windows the program is powershell.exe. A shell
                script (tests/*.sh, scripts/check.local.sh) that starts pwsh names powershell.exe, or asks CHECK_PS_BY_PS51 first
  PS51-LIST     a line of tests/ps51_suites.txt that is wrong: no such file, no such workflow, no reason
  PS51-ZERO     the repo has gov-device PowerShell and a ps51 caller, but the job would run no suite
Usage: python3 scripts/ps51_suites.py [--check | --list | --test]
Network: none. Writes: none (--test: a temporary folder). Credentials: none.
Output: findings, then "PS51 SUITES PASS|FAIL suites=N findings=N". Exit 1 on a finding.
"""
import argparse
import fnmatch
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LIST = "tests/ps51_suites.txt"
SMOKES = ("tests/webbridge_contract.ps1", "tests/webbridge_smoke.ps1")
CALLER = re.compile(r"uses:\s*\S*/\.github/workflows/reusable-ps51\.yml(?:@|\s|$)")
# A program start: "pwsh" as the first item of an argument list, or shutil.which("pwsh"). A comment or a message is no start.
START = re.compile(r"""(?:[\[(]\s*["']pwsh["'])""")
SHELL_START = re.compile(r"(?:^|[\s(;&|])pwsh\s+-")
FIXTURE = re.compile(r"^tests/(?:fake-pnp/|(?:[^/]+/)*[^/]*fixture)")   # a stand-in module or sample files, no suite
COMMENT = re.compile(r"<#.*?#>|(?m:^[ \t]*#[^\n]*$)", re.S)


def tracked(root):
    """Return the tracked files of the repo.

    Args:
        root: The repo folder.

    Returns:
        A list of paths with "/" (empty when git fails).
    """
    run = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True, encoding="utf-8", check=False)
    return [f for f in run.stdout.split("\0") if f and (root / f).is_file()]


def read(path):
    """Return the text of a file; a missing file is an empty text."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def caller_value(text, key):
    """Return the value of a "with:" input in the text of a caller workflow, or an empty string."""
    m = re.search(r"^\s+" + key + r":\s*([^#\n]*)", text, re.M)
    return m.group(1).strip().strip("'\"") if m else ""


def every_pull_request(text):
    """Return True when a caller workflow runs on every pull request: no paths, branches or "if:" filter, and opened + synchronize."""
    code = "\n".join(x.split("#")[0] for x in text.splitlines())
    if not re.search(r"^on:.*\bpull_request\b(?!_)|^\s+pull_request:", code, re.M):
        return False
    if re.search(r"^\s+(paths|paths-ignore|branches|branches-ignore|if):", code, re.M):
        return False
    return not re.search(r"^\s+types:", code, re.M) or all(re.search(r"\b" + t + r"\b", code) for t in ("opened", "synchronize"))


def job_suites(root, files):
    """Return the suites that reusable-ps51.yml finds by itself: Test-*.ps1 in test_dir, and the smoke scripts.

    Args:
        root: The repo folder.
        files: The tracked files.

    Returns:
        (has_caller, suites): has_caller is False when no workflow of this repo calls reusable-ps51.yml.
    """
    texts = [read(root / f) for f in files if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", f)]
    texts = [t for t in texts if CALLER.search(t)]
    if not texts:
        return False, []
    test_dir = caller_value(texts[0], "test_dir") or "tests/ps"
    smoke = caller_value(texts[0], "smoke_script")
    suites = [f for f in files if fnmatch.fnmatchcase(f, test_dir + "/Test-*.ps1") and "/" not in f[len(test_dir) + 1:]]
    return True, suites + ([smoke] if smoke else [s for s in SMOKES if s in files])


def listed(root, files):
    """Read tests/ps51_suites.txt.

    Args:
        root: The repo folder.
        files: The tracked files.

    Returns:
        (suites, other, findings): suites from plain and "by:" lines, the "not-a-test" files, and the PS51-LIST findings.
    """
    suites, other, bad = [], [], []
    for n, line in enumerate(read(root / LIST).splitlines(), 1):
        words = line.split("#")[0].split()
        if not words:
            continue
        if words[0] == "by:":
            hits = [f for g in words[2:] for f in files if fnmatch.fnmatchcase(f, g)]
            flow = read(root / words[1]) if len(words) > 2 else ""
            if not hits or "pull_request" not in flow or not re.search(r"powershell", flow):
                bad.append(f"PS51-LIST {LIST}:{n}: needs a workflow with pull_request and powershell, and a pattern that finds a file")
            suites += hits
        elif words[0] == "runs:":
            hits = [f for g in words[2:] for f in files if fnmatch.fnmatchcase(f, g) and g.rsplit("/", 1)[-1] in read(root / words[1])]
            if not hits:
                bad.append(f"PS51-LIST {LIST}:{n}: needs a suite whose text holds the pattern, and a pattern that finds a file")
            suites += words[1:2] + hits
        elif words[0] == "not-a-test:":
            if len(words) < 4 or words[1] not in files:
                bad.append(f"PS51-LIST {LIST}:{n}: needs a tracked file and a reason of 2 words or more")
            other += words[1:2]
        elif words[0] in files and words[0].endswith(".ps1"):
            suites.append(words[0])
        else:
            bad.append(f"PS51-LIST {LIST}:{n}: no tracked file {words[0]}")
    return suites, other, bad


def covered(root, files, start):
    """Return the test files that a run reaches: the start files, then each .ps1 file that a reached file names."""
    todo, seen = list(start), set(start)
    names = {f: f.rsplit("/", 1)[-1] for f in files if f.startswith("tests/") and f.endswith(".ps1")}
    while todo:
        text = COMMENT.sub("", read(root / todo.pop()))   # "left out: Test-X.ps1" in a comment is no run
        for f, name in names.items():
            if f not in seen and re.search(r"(?<![\w.-])" + re.escape(name), text):
                seen.add(f)
                todo.append(f)
    return seen


def check(root):
    """Find the suites and the findings of one repo.

    Args:
        root: The repo folder.

    Returns:
        (suites, findings).
    """
    files = tracked(root)
    has_caller, suites = job_suites(root, files)
    more, other, bad = listed(root, files)
    suites = sorted(set(suites) | set(more))
    programs = [f for f in files if f.startswith(("tests/", "tools/")) and f.endswith((".py", ".js"))]
    proved = []
    for f in programs:
        text = read(root / f)
        starts = [n for n, line in enumerate(text.splitlines(), 1) if START.search(line.split("#")[0]) and "powershell.exe" not in line]
        if starts:
            bad.append(f"PS51-EXE {f}:{starts[0]}: starts pwsh {len(starts)} times; use powershell.exe on Windows (os.name == 'nt')")
        elif re.search(r"""["']powershell\.exe["']""", text) and f.startswith("tests/"):
            proved.append(f)
    for f in files:
        if f.endswith(".sh") and (f.startswith("tests/") or f == "scripts/check.local.sh"):
            text = read(root / f)
            starts = [n for n, line in enumerate(text.splitlines(), 1) if not line.lstrip().startswith("#") and SHELL_START.search(line)]
            if starts and "powershell.exe" not in text and "CHECK_PS_BY_PS51" not in text:
                bad.append(f"PS51-EXE {f}:{starts[0]}: starts pwsh {len(starts)} times; use powershell.exe on Windows, "
                           "or skip when CHECK_PS_BY_PS51 is 1")
    seen = covered(root, files, suites + proved)
    for f in files:
        if f.startswith("tests/") and f.endswith(".ps1") and not FIXTURE.match(f) and f not in seen and f not in other:
            bad.append(f"PS51-NO-RUN {f}: no run on Windows PowerShell 5.1 found (add it to {LIST})")
    gov = any(f.startswith("scripts/gov/") and f.endswith((".ps1", ".psm1")) for f in files)
    if has_caller and gov and not suites:
        bad.append("PS51-ZERO the ps51 job would run no suite")
    return suites, bad


def self_test():
    """Plant each fault in a temporary repo and look for its finding.

    Returns:
        0 when every case gives the expected findings, else 1.
    """
    ok = True
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        subprocess.run(["git", "init", "-q", d], check=True)

        def case(name, want, **write):
            nonlocal ok
            for rel, text in write.get("files", {}).items():
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            subprocess.run(["git", "-C", d, "add", "-A"], check=True)
            got = sorted({b.split()[0] for b in check(root)[1]})
            good = got == want
            ok = ok and good
            print(f"{'ok  ' if good else 'FAIL'} {name}" + ("" if good else f": got {got}, want {want}"))

        flow = "on:\n  pull_request:\njobs:\n  r:\n    uses: o/k/.github/workflows/reusable-ps51.yml@v3\n"
        case("gov code and a caller, no suite: zero", ["PS51-ZERO"],
             files={".github/workflows/ps51.yml": flow, "scripts/gov/a.ps1": "1\n"})
        case("a Test- suite and the helper that it names", [],
             files={"tests/ps/Test-A.ps1": ". ./Lib.ps1\n", "tests/ps/Lib.ps1": "1\n"})
        case("a suite that no job runs", ["PS51-NO-RUN"], files={"tests/Batch.ps1": "1\n"})
        case("a shell runner that starts pwsh is no run on 5.1", ["PS51-EXE", "PS51-NO-RUN"], files={"tests/run.sh": "pwsh -File tests/Batch.ps1\n"})
        case("the list names it with arguments", [], files={
            LIST: "tests/Batch.ps1 -Group A\n", "tests/run.sh": "[ \"$CHECK_PS_BY_PS51\" = 1 ] || pwsh -File tests/Batch.ps1\n"})
        case("the list names a missing file", ["PS51-LIST"], files={LIST: "tests/Batch.ps1\ntests/none.ps1\n"})
        case("not-a-test without a reason", ["PS51-LIST"], files={LIST: "not-a-test: tests/Batch.ps1 timer\n"})
        case("not-a-test with a reason", [], files={LIST: "not-a-test: tests/Batch.ps1 a timer, no assertion\n"})
        case("by: a workflow that does not start powershell", ["PS51-LIST"],
             files={LIST: "by: .github/workflows/w.yml tests/Batch.ps1\n", ".github/workflows/w.yml": "on: pull_request\nrun: pwsh\n"})
        case("by: a workflow on powershell", [], files={".github/workflows/w.yml": "on: pull_request\nshell: powershell\n"})
        case("a Python test that starts only pwsh", ["PS51-EXE"], files={"tests/test_a.py": 'run(["pwsh", "-File", "x"])\n'})
        case("a Python test that uses powershell.exe on Windows", [],
             files={"tests/test_a.py": 'PS = "powershell.exe" if os.name == "nt" else "pwsh"\nrun([PS, "-File", "x"])\n'})
        case("a suite that is named only in a comment", ["PS51-NO-RUN"],
             files={
            "tests/ps/Test-A.ps1": "# left out: Solo.ps1\n", "tests/ps/Solo.ps1": "1\n", "tests/ps/Lib.ps1": "",
            LIST: "not-a-test: tests/ps/Lib.ps1 an empty helper\ntests/Batch.ps1\n"})
        case("runs: a pattern that the runner does not hold", ["PS51-LIST", "PS51-NO-RUN"], files={
            "tests/A.Tests.ps1": "1\n", "tests/Run.ps1": "1\n",
            LIST: "not-a-test: tests/ps/Lib.ps1 an empty helper\ntests/Batch.ps1\nruns: tests/Run.ps1 tests/*.Tests.ps1\n",
            "tests/ps/Test-A.ps1": "./Solo.ps1\n"})
        case("runs: a pattern that the runner holds", [], files={"tests/Run.ps1": "gci -Filter '*.Tests.ps1'\n"})
        case("the suite names its helper", [], files={"tests/ps/Test-A.ps1": "./Solo.ps1\n"})
        case("a comment that names pwsh is no start", [], files={"tests/test_b.py": '# run(["pwsh"])\n'})
    print("PS51 SUITES SELF-TEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    """Run the command line.

    Args:
        argv: Arguments (default sys.argv[1:]).

    Returns:
        The exit code.
    """
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--list", action="store_true", help="print the suites, one line, and stop")
    ap.add_argument("--check", action="store_true", help="the default: print the findings")
    ap.add_argument("--test", action="store_true", help="run the self-test")
    ap.add_argument("--root", default=".", help="the repo to check")
    a = ap.parse_args(argv)
    if a.test:
        return self_test()
    suites, bad = check(Path(a.root))
    if a.list:
        flows = [read(p) for p in sorted((Path(a.root) / ".github/workflows").glob("*.y*ml"))]
        flows = [t for t in flows if CALLER.search(t)]
        if len(flows) != 1 or not every_pull_request(flows[0]):
            return 0   # the ps51 job may not run on this pull request: name no suite, so that nothing is skipped
        sys.stdout.write(" ".join(suites))  # no line end: on Windows print() writes CR LF
        return 0
    for line in bad:
        print(line)
    print(f"PS51 SUITES {'FAIL' if bad else 'PASS'} suites={len(suites)} findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
