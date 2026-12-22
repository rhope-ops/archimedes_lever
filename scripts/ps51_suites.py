#!/usr/bin/env python3
"""List the PowerShell suites that the ps51 job runs, and fail when a suite has no run on Windows PowerShell 5.1.

Prevents: a PowerShell test that runs only on PowerShell 7 (the gov computer has 5.1 only), and a test that no job runs.
Rule (docs/rules/powershell-tests.md): in CI each PowerShell suite runs once, on Windows PowerShell 5.1, in the ps51 job.
A run of pwsh 7 on Linux is a quick look and no proof.
The ps51 job (reusable-ps51.yml) runs: <test_dir>/Test-*.ps1, the smoke script, and each line of tests/ps51_suites.txt:
  tests/x.ps1 ARG ...                      one more suite with its arguments
  by: .github/workflows/w.yml tests/*_unit.ps1   another workflow of this repo runs these on Windows PowerShell on each pull request:
                                           no event filter, and an "if:" may only read the output of an earlier job or step (or is always())
  runs: tests/Run-Tests.ps1 tests/*.Tests.ps1    a suite that finds its test files by a pattern; its text holds the file part of it
There is no line that leaves a file out: a tool or a timer is no test, so it is not under tests/ (move it to tools/).
Findings:
  PS51-NO-RUN   a tracked tests/**/*.ps1 file that nothing above runs, and that no such suite names (a helper is named by its suite;
                a name in a comment or in a message is no run)
  PS51-EXE      a line of a test program (.py, .js) starts pwsh by its name: on Windows the program is powershell.exe. A shell
                script (tests/*.sh, scripts/check.local.sh) that starts pwsh names powershell.exe, or asks CHECK_PS_BY_PS51 first
  PS51-LIST     a line of tests/ps51_suites.txt that is wrong: no such file, no such workflow, a workflow that a filter can skip
  PS51-PATHS    PowerShell files outside each folder of the caller's ps_paths, so PSScriptAnalyzer does not read them on 5.1
  PS51-CALLER   the caller of reusable-ps51.yml does not run on every pull request (a filter, or no such event), or a project
                with PowerShell files has no caller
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
SUITE_GLOB = "Test-*.ps1"      # what the ps51 job looks for in test_dir; the self-test compares these with reusable-ps51.yml
LINT_DEFAULT = "scripts/gov,app"   # its ps_paths default
SMOKES = ("tests/webbridge_contract.ps1", "tests/webbridge_smoke.ps1")
CALLER = re.compile(r"uses:\s*\S*/\.github/workflows/reusable-ps51\.yml(?:@|\s|$)")
# A program start: "pwsh" as the first item of an argument list, shutil.which("pwsh"), or a name that gets "pwsh". A comment or a
# message is no start.
START = re.compile(r"""(?:[\[(]|(?<![=!<>])=(?!=))\s*["']pwsh["']""")
SHELL_START = re.compile(r"(?:^|[\s(;&|])pwsh\s+-")
FIXTURE = re.compile(r"^tests/(?:fake-pnp/|(?:[^/]+/)*[^/]*fixture)")   # a stand-in module or sample files, no suite
COMMENT = re.compile(r"<#.*?#>|(?m:^[ \t]*#[^\n]*$)|\b(?i:Write-(?:Host|Output|Warning|Error|Verbose)|throw)\b[^\n;|}]*", re.S)
CONDITION = re.compile(r"^\s+(?:- )?if:\s*(.*)$", re.M)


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


def every_pull_request(text, conditions=False):
    """Say whether a workflow runs on every pull request: no paths or branches filter, no "if:", and opened + synchronize.

    Args:
        text: The text of the workflow.
        conditions: True: an "if:" is allowed when it reads an output or a result of an earlier job or step, or the runner, or is always().

    Returns:
        True or False.
    """
    code = "\n".join(x.split("#")[0] for x in text.splitlines())
    if not re.search(r"^on:.*\bpull_request\b(?!_)|^\s+pull_request:", code, re.M):
        return False
    if re.search(r"^\s+(paths|paths-ignore|branches|branches-ignore):", code, re.M):
        return False
    if not all(conditions and (re.search(r"\b(?:needs|steps)\.[\w-]+\.|\brunner\.", c) and not re.search(r"\bfalse\b(?!')", c)
                               or re.fullmatch(r"always\(\)|\$\{\{ *always\(\) *\}\}", c.strip()))
               for c in CONDITION.findall(code)):
        return False
    return not re.search(r"^\s+types:", code, re.M) or all(re.search(r"\b" + t + r"\b", code) for t in ("opened", "synchronize"))


def callers(root, files):
    """Return the texts of the workflows that call reusable-ps51.yml."""
    texts = [read(root / f) for f in files if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", f)]
    return [t for t in texts if CALLER.search(t)]


def unread(root, files):
    """Find the PowerShell files that PSScriptAnalyzer does not read in the ps51 job.

    Args:
        root: The repo folder.
        files: The tracked files.

    Returns:
        The findings: one line for each folder.
    """
    texts = callers(root, files)
    if not texts:
        return []
    paths = [x.strip().rstrip("+").strip("/") for x in (caller_value(texts[0], "ps_paths") or LINT_DEFAULT).split(",") if x.strip()]
    left = {}
    for f in files:
        if f.endswith((".ps1", ".psm1")) and "/paste/" not in "/" + f and not FIXTURE.match(f) and not f.startswith("rounds/") \
                and not any(f.startswith(p + "/") for p in paths):
            left.setdefault(f.rsplit("/", 1)[0] if "/" in f else ".", []).append(f)
    return [f"PS51-PATHS {folder}: {len(names)} PowerShell files are in no folder of ps_paths ({','.join(paths)})"
            for folder, names in sorted(left.items())]


def job_suites(root, files):
    """Return the suites that reusable-ps51.yml finds by itself: Test-*.ps1 in test_dir, and the smoke scripts.

    Args:
        root: The repo folder.
        files: The tracked files.

    Returns:
        (has_caller, suites): has_caller is False when no workflow of this repo calls reusable-ps51.yml.
    """
    texts = callers(root, files)
    if not texts:
        return False, []
    test_dir = caller_value(texts[0], "test_dir") or "tests/ps"
    smoke = caller_value(texts[0], "smoke_script")
    suites = [f for f in files if fnmatch.fnmatchcase(f, test_dir + "/" + SUITE_GLOB) and "/" not in f[len(test_dir) + 1:]]
    return True, suites + ([smoke] if smoke else [s for s in SMOKES if s in files])


def listed(root, files):
    """Read tests/ps51_suites.txt.

    Args:
        root: The repo folder.
        files: The tracked files.

    Returns:
        (suites, findings): suites from plain, "by:" and "runs:" lines, and the PS51-LIST findings.
    """
    suites, bad = [], []
    for n, line in enumerate(read(root / LIST).splitlines(), 1):
        words = line.split("#")[0].split()
        if not words:
            continue
        if words[0] == "by:":
            flow = COMMENT.sub("", read(root / words[1])) if len(words) > 2 else ""
            hits = [f for g in words[2:] for f in files if fnmatch.fnmatchcase(f, g) and g.rsplit("/", 1)[-1] in flow]
            if not hits or not every_pull_request(flow, conditions=True) or not re.search(r"shell: powershell\b|\bpowershell\.exe\b", flow):
                bad.append(f"PS51-LIST {LIST}:{n}: needs a workflow that runs on every pull request, on Windows PowerShell, and whose text "
                           "holds the pattern, and a pattern that finds a file")
                hits = []
            suites += hits
        elif words[0] == "runs:":
            hits = [f for g in words[2:] for f in files if fnmatch.fnmatchcase(f, g) and g.rsplit("/", 1)[-1] in read(root / words[1])]
            if not hits:
                bad.append(f"PS51-LIST {LIST}:{n}: needs a suite whose text holds the pattern, and a pattern that finds a file")
            suites += words[1:2] + hits
        elif words[0] in files and words[0].endswith(".ps1"):
            suites.append(words[0])
        else:
            bad.append(f"PS51-LIST {LIST}:{n}: no tracked file {words[0]}")
    return suites, bad


def covered(root, files, start):
    """Return the test files that a run reaches: the start files, then each .ps1 file that a reached file names.

    Two files with one name in two folders: the name alone reaches the one in the same folder; the other needs its folder too.

    Args:
        root: The repo folder.
        files: The tracked files.
        start: The suites that a job starts.

    Returns:
        A set of paths.
    """
    todo, seen = list(start), set(start)
    names = {f: f.rsplit("/", 1)[-1] for f in files if f.startswith("tests/") and f.endswith(".ps1")}
    while todo:
        at = todo.pop()
        text = COMMENT.sub("", read(root / at)).replace("\\", "/")   # "left out: Test-X.ps1" in a comment is no run
        for f, name in names.items():
            twin = list(names.values()).count(name) > 1 and f.rsplit("/", 1)[0] != at.rsplit("/", 1)[0]
            if f not in seen and re.search(r"(?<![\w.-])" + re.escape("/".join(f.split("/")[-2:]) if twin else name), text):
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
    more, bad = listed(root, files)
    bad += unread(root, files)
    if has_caller and not any(every_pull_request(t) for t in callers(root, files)):
        bad.append("PS51-CALLER the workflow that calls reusable-ps51.yml does not run on every pull request")
    if not has_caller and (root / ".check.lock").is_file() and any(f.endswith((".ps1", ".psm1")) for f in files):
        bad.append("PS51-CALLER no workflow calls reusable-ps51.yml, so nothing checks the PowerShell files on Windows PowerShell 5.1")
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
        if f.startswith("tests/") and f.endswith(".ps1") and not FIXTURE.match(f) and f not in seen:
            bad.append(f"PS51-NO-RUN {f}: no run on Windows PowerShell 5.1 found (add it to {LIST}; a tool goes to tools/)")
    gov = any(f.startswith("scripts/gov/") and f.endswith((".ps1", ".psm1")) for f in files)
    if has_caller and gov and not suites:
        bad.append("PS51-ZERO the ps51 job would run no suite")
    return suites, bad


def same_rule_as_the_job():
    """Compare the search rule here with the text of reusable-ps51.yml (in the kit).

    Returns:
        True when they are the same, or when this is no kit.
    """
    job = read(Path(__file__).resolve().parent.parent / ".github/workflows/reusable-ps51.yml")
    if not job:
        print("SKIP  the search rule of the ps51 job: its workflow is in the kit only")
        return True
    smokes = re.search(r"\$candidate in @\(([^)]*)\)", job)
    same = {"the suite pattern": f"-LiteralPath $env:TEST_DIR -Filter '{SUITE_GLOB}' -File" in job,
            "the smoke scripts": bool(smokes) and tuple(re.findall(r"'([^']+)'", smokes.group(1))) == SMOKES,
            "the list file": f"Get-Content -LiteralPath '{LIST}'" in job, "the default ps_paths": f"else {{ '{LINT_DEFAULT}' }}" in job}
    for name, good in same.items():
        print(f"{'ok  ' if good else 'FAIL'} {name}: the same here and in reusable-ps51.yml")
    return all(same.values())


def path_cases(root, case, flow):
    """The cases of a suite in another folder, of ps_paths and of the caller's events.

    Args:
        root: the temporary repo.
        case: the case function of self_test().
        flow: the text of a caller workflow.

    Returns:
        True when the search rule is the one of the ps51 job (each case() records its own result).
    """
    case("a comment that names pwsh is no start", [], files={"tests/test_b.py": '# run(["pwsh"])\n'})
    for rel in ("tests/ps/sub/Test-Deep.ps1", "tests/Test-New.ps1", "tests/new_smoke.ps1", "tests/ps/New-Suite.ps1", "tests/ps/sub/Test-A.ps1"):
        case(f"a suite that nothing runs: {rel}", ["PS51-NO-RUN"], files={rel: "1\n"})
        (root / rel).unlink()
    gov = {"scripts/gov/a.ps1": "1\n", "app/b.ps1": "1\n"}
    for value, want in (('"tests/ps"', ["PS51-PATHS"]), ('"scripts/gov,app"  # tests/ps later', ["PS51-PATHS"]), ('""', ["PS51-PATHS"]),
                        ("scripts/gov,app,tests/psx", ["PS51-PATHS"]), ("scripts/gov,app+", ["PS51-PATHS"]),
                        ("scripts/gov,app+,tests", []), ("scripts/gov, app, tests", [])):
        case(f"ps_paths: {value}", want, files={**gov, ".github/workflows/ps51.yml": flow.replace("scripts/gov,tests", value)})
    case("ps_paths names each folder", [], files={".github/workflows/ps51.yml": flow.replace("scripts/gov,tests", "scripts/gov,app,tests")})
    flow = flow.replace("scripts/gov,tests", "scripts/gov,app,tests")
    same = same_rule_as_the_job()
    for name, on in (("a paths filter", "on:\n  pull_request:\n    paths: [app/**]\n"), ("a manual run only", "on: [workflow_dispatch]\n")):
        case("the caller has " + name, ["PS51-CALLER"], files={".github/workflows/ps51.yml": on + flow[flow.index("jobs:"):]})
    return same


def list_cases(case):
    """The cases of the lines of tests/ps51_suites.txt: a kind that does not exist, and the workflow of a "by:" line.

    Args:
        case: the case function of self_test().
    """
    for line in ("not-a-test: tests/Batch.ps1 a timer, no assertion", "known: tests PSAvoidGlobalVars 3 old test globals", "parse-only: tests old tests"):
        case(f"no line leaves a file or a rule out: {line.split()[0]}", ["PS51-LIST", "PS51-NO-RUN"], files={LIST: line + "\n"})
    run = "jobs:\n  a:\n    steps:\n      - shell: powershell\n        run: powershell.exe -File tests/Batch.ps1\n"
    red = ["PS51-LIST", "PS51-NO-RUN"]
    by = "by: .github/workflows/w.yml tests/Batch.ps1\n"
    for name, text, want in (
            ("does not start powershell", "on: pull_request\n" + run.replace("powershell", "pwsh"), red),
            ("has a paths filter", "on:\n  pull_request:\n    paths: [none/**]\n" + run, red),
            ("has a job that never runs", "on: pull_request\n" + run.replace("    steps:", "    if: false\n    steps:"), red),
            ("has an if: of another kind", "on: pull_request\n" + run.replace("    steps:", "    if: github.actor == 'x'\n    steps:"), red),
            ("names the suite only in a comment", "on: pull_request\n" + run.replace("run: ", "run: x\n        # "), red),
            ("asks an earlier job", "on: pull_request\n" + run.replace("    steps:", "    if: needs.changes.outputs.engine == 'true'\n    steps:"), []),
            ("has a step that always runs", "on: pull_request\n" + run.replace("    steps:", "    if: always()\n    steps:"), []),
            ("runs on powershell", "on: pull_request\n" + run, [])):
        case(f"by: a workflow that {name}", want, files={LIST: by, ".github/workflows/w.yml": text})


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

        flow = "on:\n  pull_request:\njobs:\n  r:\n    uses: o/k/.github/workflows/reusable-ps51.yml@v3\n    with:\n      ps_paths: scripts/gov,tests\n"
        case("a project with PowerShell files and no caller", ["PS51-CALLER"], files={".check.lock": "{}\n", "scripts/gov/a.ps1": "1\n"})
        (root / ".check.lock").unlink()
        case("gov code and a caller, no suite: zero", ["PS51-ZERO"],
             files={".github/workflows/ps51.yml": flow, "scripts/gov/a.ps1": "1\n"})
        case("a Test- suite and the helper that it names", [],
             files={"tests/ps/Test-A.ps1": ". ./Lib.ps1\n", "tests/ps/Lib.ps1": "1\n"})
        case("a suite that no job runs", ["PS51-NO-RUN"], files={"tests/Batch.ps1": "1\n"})
        case("a shell runner that starts pwsh is no run on 5.1", ["PS51-EXE", "PS51-NO-RUN"], files={"tests/run.sh": "pwsh -File tests/Batch.ps1\n"})
        case("the list names it with arguments", [], files={
            LIST: "tests/Batch.ps1 -Group A\n", "tests/run.sh": "[ \"$CHECK_PS_BY_PS51\" = 1 ] || pwsh -File tests/Batch.ps1\n"})
        case("the list names a missing file", ["PS51-LIST"], files={LIST: "tests/Batch.ps1\ntests/none.ps1\n"})
        list_cases(case)
        case("a Python test that starts only pwsh", ["PS51-EXE"], files={"tests/test_a.py": 'run(["pwsh", "-File", "x"])\n'})
        case("a Python test that sets a name to pwsh", ["PS51-EXE"], files={"tests/test_a.py": 'PS = "pwsh"\nrun([PS, "-File", "x"])\n'})
        case("a Python test that uses powershell.exe on Windows", [],
             files={"tests/test_a.py": 'PS = "powershell.exe" if os.name == "nt" else "pwsh"\nrun([PS, "-File", "x"])\n'})
        case("a suite that is named only in a comment", ["PS51-NO-RUN"],
             files={
            "tests/ps/Test-A.ps1": ". ./Lib.ps1\n# left out: Solo.ps1\n", "tests/ps/Solo.ps1": "1\n", LIST: "tests/Batch.ps1\n"})
        case("a suite that is named only in a message", ["PS51-NO-RUN"],
             files={"tests/ps/Test-A.ps1": ". ./Lib.ps1\nWrite-Host 'run Solo.ps1 by hand'\n"})
        case("runs: a pattern that the runner does not hold", ["PS51-LIST", "PS51-NO-RUN"], files={
            "tests/A.Tests.ps1": "1\n", "tests/Run.ps1": "1\n",
            LIST: "tests/Batch.ps1\nruns: tests/Run.ps1 tests/*.Tests.ps1\n", "tests/ps/Test-A.ps1": ". ./Lib.ps1\n./Solo.ps1\n"})
        case("runs: a pattern that the runner holds", [], files={"tests/Run.ps1": "gci -Filter '*.Tests.ps1'\n"})
        ok = path_cases(root, case, flow) and ok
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
        sys.stdout.write(" ".join(suites))  # no line end: on Windows print() writes CR LF
        return 0
    for line in bad:
        print(line)
    print(f"PS51 SUITES {'FAIL' if bad else 'PASS'} suites={len(suites)} findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
