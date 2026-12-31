#!/usr/bin/env python3
"""List the PowerShell suites that the ps51 job runs, and fail when a suite has no run on Windows PowerShell 5.1.

Prevents: a PowerShell test that runs only on PowerShell 7 (the gov computer has 5.1 only), and a test that no job runs.
Rule (docs/rules/powershell-tests.md): in CI each PowerShell suite runs once, on Windows PowerShell 5.1, in the ps51 job.
A run of pwsh 7 on Linux is a quick look and no proof.
The ps51 job (reusable-ps51.yml) runs: <test_dir>/Test-*.ps1, the smoke script, and each line of tests/ps51_suites.txt:
  tests/x.ps1 ARG ...                      one more suite with its arguments
  by: .github/workflows/w.yml tests/*_unit.ps1   another workflow of this repo runs these on Windows PowerShell on each pull request:
                                           no event filter; the step that starts them names the pattern, and its "if:" and the one of its job
                                           may only compare an output of an earlier job or step with 'true' (or is always())
There is no line that leaves a file out: a tool or a timer is no test, so it is not under tests/ (move it to tools/).
The text of a shell or Python test is no proof of a run: a test in it can be off in CI. Two guesses stay:
  - a started .ps1 file that names another .ps1 file in its code counts as its runner; an "if" there can hide a run
  - in a "by:" step, an "if", an early "exit" or "& $var" can hide a run, for example if ($false) { powershell.exe -File tests/x.ps1 };
    and a condition such as "engine == 'true'" skips the suites on a pull request that does not change the engine
Findings:
  PS51-NO-RUN   a tracked tests/**/*.ps1 file that nothing above runs, and that no such suite names (a helper is named by its suite;
                a name in a comment or in a message is no run; a suite that looks for files with Get-ChildItem and $PSScriptRoot in
                one line names each file of its folder that fits -Filter '*.Tests.ps1' of that line)
  PS51-EXE      a line of a test program (.py, .js) starts pwsh by its name: on Windows the program is powershell.exe. A shell
                script (tests/*.sh, scripts/check.local.sh) that starts pwsh names powershell.exe, or asks CHECK_PS_BY_PS51 first.
                A PowerShell test that names pwsh as a program names powershell.exe too, or starts (Get-Process -Id $PID).Path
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
import os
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
PS_START = re.compile(r"""(?i)(?:["']pwsh(?:\.exe)?["']|\bGet-Command\s+(?:-Name\s+)?pwsh\b|(?:^|[;{(|&=])\s*pwsh(?:\.exe)?\s+-)""", re.M)
SHELL_START = re.compile(r"(?:^|[\s(;&|])pwsh\s+-")
FIXTURE = re.compile(r"^tests/(?:fake-pnp/|(?:[^/]+/)*[^/]*fixture)")   # a stand-in module or sample files, no suite
COMMENT = re.compile(r"<#.*?#>|(?m:(?:^|(?<=\s))#[^\n]*$)|\b(?i:Write-(?:Host|Output|Warning|Error|Verbose|Information)|throw|echo|printf)\b[^\n;|}]*", re.S)
CONDITION = re.compile(r"^\s+(?:- )?if:\s*(.*)$", re.M)
# The conditions that a step with suites, and its job, may have.
TRUE_OR_ALWAYS = re.compile(r"(?:\$\{\{\s*)?(?:always\(\)|(?:needs|steps)\.[\w-]+\.outputs\.[\w-]+\s*==\s*'true')(?:\s*\}\})?")
# A start in the text of a step: powershell.exe -File, a call with & or a dot-source. Then the file, or a variable that holds it.
START_OF = r"""(?:\bpowershell(?:\.exe)?\b[^\n]*\s-File|(?m:^|(?<=[\s;{(=]))[&.])\s+["']?"""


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
    if re.search(r"^\s+(paths|paths-ignore|branches|branches-ignore):|\bpull_request:.*\b(?:paths|branches)\b", code, re.M):
        return False
    if not all(conditions and (re.search(r"\b(?:needs|steps)\.[\w-]+\.|\brunner\.", c) and not re.search(r"\bfalse\b(?!')", c)
                               or re.fullmatch(r"always\(\)|\$\{\{ *always\(\) *\}\}", c.strip()))
               for c in CONDITION.findall(code)):
        return False
    line = re.search(r"\bpull_request:.*\btypes:(.*)", code)   # the events on the line of pull_request itself, else on their own lines
    types = line.group(1) if line else code if re.search(r"^\s+types:", code, re.M) else None
    return types is None or all(re.search(r"\b" + t + r"\b", types) for t in ("opened", "synchronize"))


def callers(root, files):
    """Return the texts of the workflows that call reusable-ps51.yml."""
    texts = [read(root / f) for f in files if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", f)]
    return [t for t in texts if CALLER.search(t)]


def proof_callers(root, files):
    """Return the callers whose settings count: those that run on each pull request, so a night run hides nothing.

    With no such caller (PS51-CALLER names that) it returns every caller.
    """
    texts = callers(root, files)
    return [t for t in texts if every_pull_request(t)] or texts


def unread(root, files):
    """Find the PowerShell files that PSScriptAnalyzer does not read in the ps51 job. Each caller of a pull request must name them all.

    Args:
        root: The repo folder.
        files: The tracked files.

    Returns:
        The findings: one line for each folder.
    """
    bad = []
    for value in sorted({caller_value(t, "ps_paths") or LINT_DEFAULT for t in proof_callers(root, files)}):
        paths = [x.strip().rstrip("+").strip("/") for x in value.split(",") if x.strip()]
        left = {}
        for f in files:
            if f.endswith((".ps1", ".psm1")) and "/paste/" not in "/" + f and not FIXTURE.match(f) and not f.startswith("rounds/") \
                    and not any(f.startswith(p + "/") for p in paths):
                left.setdefault(f.rsplit("/", 1)[0] if "/" in f else ".", []).append(f)
        bad += [f"PS51-PATHS {folder}: {len(names)} PowerShell files are in no folder of ps_paths ({','.join(paths)})"
                for folder, names in sorted(left.items())]
    return bad


def job_suites(root, files):
    """Return the suites that reusable-ps51.yml finds by itself: Test-*.ps1 in test_dir, and the smoke scripts.

    Args:
        root: The repo folder.
        files: The tracked files.

    Returns:
        (has_caller, suites): has_caller is False when no workflow of this repo calls reusable-ps51.yml.
    """
    suites = []
    texts = proof_callers(root, files)
    for text in texts:   # each of these jobs runs its own suites
        test_dir = caller_value(text, "test_dir") or "tests/ps"
        smoke = caller_value(text, "smoke_script")
        suites += [f for f in files if fnmatch.fnmatchcase(f, test_dir + "/" + SUITE_GLOB) and "/" not in f[len(test_dir) + 1:]]
        suites += [smoke] if smoke else [s for s in SMOKES if s in files]
    return bool(texts), suites


def part(text, start, indent):
    """Return the lines of a text from a line on, up to the next line that is not deeper than indent.

    Args:
        text: The lines.
        start: The index of the first line.
        indent: The indent of that first line.

    Returns:
        A list of lines.
    """
    end = start + 1
    while end < len(text) and (not text[end].strip() or len(text[end]) - len(text[end].lstrip()) > indent):
        end += 1
    return text[start:end]


def starting_steps(flow):
    """Return the text of each workflow step that starts a program on Windows PowerShell and cannot be skipped or ignored.

    Args:
        flow: The text of a workflow with no comments and no messages.

    Returns:
        A list with the text of the "run:" of each such step.
    """
    lines, found = flow.splitlines(), []
    jobs = next((n for n, line in enumerate(lines) if re.match(r"jobs:\s*$", line)), len(lines))
    top = re.search(r"^defaults:\n\s+run:\n\s+shell:\s*powershell\b", "\n".join(lines[:jobs]), re.M)
    deep = next((len(x) - len(x.lstrip()) for x in lines[jobs + 1:] if x.strip()), 0)
    for n in range(jobs + 1, len(lines)):
        if len(lines[n]) - len(lines[n].lstrip()) != deep or not re.match(r"\s+[\w-]+:\s*$", lines[n]):
            continue
        job = part(lines, n, deep)
        at = next((k for k, line in enumerate(job) if re.match(r"\s+steps:\s*$", line)), len(job))
        # A "-" of a step can stand at the indent of "steps:" itself.
        first = next((k for k in range(at + 1, len(job)) if job[k].lstrip().startswith("- ")), len(job))
        if first == len(job):
            continue
        indent = len(job[first]) - len(job[first].lstrip())
        end = next((k for k in range(first, len(job)) if job[k].strip() and len(job[k]) - len(job[k].lstrip()) < indent), len(job))
        head = "\n".join(job[1:at] + job[end:])
        shell = top or re.search(r"defaults:\n\s+run:\n\s+shell:\s*powershell\b", head)
        for k in range(first, end):
            if not re.match(r"\s{%d}- " % indent, job[k]):
                continue
            step = part(job[:end], k, indent)
            step[0] = step[0].replace("- ", "  ", 1)
            keys = "\n".join(x for x in step if re.match(r"\s{%d}[\w-]+:" % (indent + 2), x))
            run = next((m for m, x in enumerate(step) if re.match(r"\s{%d}run:" % (indent + 2), x)), None)
            if run is None or re.search(r"^\s+continue-on-error:(?!\s*false\b)", head + "\n" + keys, re.M):
                continue
            text = "\n".join(part(step, run, indent + 2)).replace("run:", "", 1)
            windows = re.search(r"\bpowershell\.exe\b", text) or re.search(r"^\s+shell:\s*powershell\b", keys, re.M) \
                or (shell and not re.search(r"^\s+shell:", keys, re.M))
            if windows and all(TRUE_OR_ALWAYS.fullmatch(c.strip()) for c in CONDITION.findall(head + "\n" + keys)):
                found.append(text)
    return found


def starts(step, name):
    """Say whether the text of a step starts a file: by its name, or by a variable when the text also holds the name.

    Args:
        step: The text of the "run:" of a step.
        name: The file name or pattern.

    Returns:
        True or False.
    """
    return name in step and bool(re.search(START_OF + r"(?:[^\s;|]*" + re.escape(name) + r"|\$)", step))


def listed(root, files):
    """Read tests/ps51_suites.txt.

    Args:
        root: The repo folder.
        files: The tracked files.

    Returns:
        (suites, findings): the suites of the plain and "by:" lines, and the PS51-LIST findings.
    """
    suites, bad = [], []
    for n, line in enumerate(read(root / LIST).splitlines(), 1):
        words = line.split("#")[0].split()
        if not words:
            continue
        if words[0] == "by:":
            flow = COMMENT.sub("", read(root / words[1])) if len(words) > 2 else ""
            steps = starting_steps(flow)
            hits = [f for g in words[2:] for f in files if fnmatch.fnmatchcase(f, g) and any(starts(t, g.rsplit("/", 1)[-1]) for t in steps)]
            if hits and every_pull_request(flow, conditions=True):
                suites += hits
            else:
                bad.append(f"PS51-LIST {LIST}:{n}: needs a workflow that runs on every pull request, with a step that names the pattern and "
                           "starts the files on Windows PowerShell with no other condition, and a pattern that finds a file")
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
        found = [m for line in text.splitlines() if "Get-ChildItem" in line and "$PSScriptRoot" in line for m in re.findall(r"-Filter '(\*\.Tests\.ps1)'", line)]
        for f, name in names.items():
            if f not in seen and f.rsplit("/", 1)[0] == at.rsplit("/", 1)[0] and any(fnmatch.fnmatchcase(name, g) for g in found):
                seen.add(f)
                todo.append(f)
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
    for f in programs:
        text = read(root / f)
        starts = [n for n, line in enumerate(text.splitlines(), 1) if START.search(line.split("#")[0]) and "powershell.exe" not in line]
        if starts:
            bad.append(f"PS51-EXE {f}:{starts[0]}: starts pwsh {len(starts)} times; use powershell.exe on Windows (os.name == 'nt')")
    for f in files:
        if f.endswith(".sh") and (f.startswith("tests/") or f == "scripts/check.local.sh"):
            text = read(root / f)
            starts = [n for n, line in enumerate(text.splitlines(), 1) if not line.lstrip().startswith("#") and SHELL_START.search(line)]
            if starts and "powershell.exe" not in text and "CHECK_PS_BY_PS51" not in text:
                bad.append(f"PS51-EXE {f}:{starts[0]}: starts pwsh {len(starts)} times; use powershell.exe on Windows, "
                           "or skip when CHECK_PS_BY_PS51 is 1")
    for f in files:
        if f.startswith("tests/") and f.endswith((".ps1", ".psm1")) and not FIXTURE.match(f):
            text = COMMENT.sub("", read(root / f))
            if PS_START.search(text) and "powershell.exe" not in text:
                bad.append(f"PS51-EXE {f}: names pwsh as a program; use powershell.exe on Windows, or (Get-Process -Id $PID).Path")
    seen = covered(root, files, suites)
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
    two_caller_cases(root, case, flow)
    return same


def two_caller_cases(root, case, flow):
    """The caller that runs on each pull request is the proof, not the first file name; and the events of a caller on one line.

    Args:
        root: the temporary repo.
        case: the case function of self_test().
        flow: the text of a correct caller workflow.
    """
    ps51, night = ".github/workflows/ps51.yml", ".github/workflows/main-checks.yml"
    for text, want in (("{types: [opened, synchronize, reopened, ready_for_review]}", []), ("{types: [opened]}", ["PS51-CALLER"]),
                       ("{types: [reopened, synchronize]}", ["PS51-CALLER"]), ("{branches: [main]}", ["PS51-CALLER"])):
        case(f"the caller has on one line: {text}", want, files={ps51: flow.replace("pull_request:", "pull_request: " + text)})
    main = flow.replace("pull_request:", "schedule: [{ cron: '23 8 * * *' }]")
    case("a night run beside a correct caller", [], files={ps51: flow, night: main})
    case("a bad ps_paths, and a night run with a good one", ["PS51-PATHS"], files={ps51: flow.replace("scripts/gov,app,tests", "scripts/gov,tests")})
    case("a bad test_dir, and a night run with a good one", ["PS51-NO-RUN"], files={ps51: flow + "      test_dir: tests/none\n"})
    case("a night run with a bad ps_paths and a bad test_dir", [], files={
        ps51: flow, night: main.replace("scripts/gov,app,tests", "none") + "      test_dir: tests/none\n"})
    case("two callers on each pull request, one with a bad ps_paths", ["PS51-PATHS"], files={
        ps51: flow.replace("scripts/gov,app,tests", "scripts/gov,tests"), night: flow})
    (root / night).unlink()
    case("one correct caller again", [], files={ps51: flow})


def list_cases(case, root):
    """The cases of the lines of tests/ps51_suites.txt: a kind that does not exist, and the workflow of a "by:" line.

    Args:
        case: the case function of self_test().
        root: the test repo.
    """
    for line in ("not-a-test: tests/Batch.ps1 a timer, no assertion", "known: tests PSAvoidGlobalVars 3 old test globals", "parse-only: tests old tests"):
        case(f"no line leaves a file or a rule out: {line.split()[0]}", ["PS51-LIST", "PS51-NO-RUN"], files={LIST: line + "\n"})
    run = "jobs:\n  a:\n    steps:\n      - shell: powershell\n        run: powershell.exe -File tests/Batch.ps1\n"
    red = ["PS51-LIST", "PS51-NO-RUN"]
    by = "by: .github/workflows/w.yml tests/Batch.ps1\n"
    for name, text, want in (
            ("does not start powershell", "on: pull_request\n" + run.replace("powershell", "pwsh"), red),
            ("has a paths filter", "on:\n  pull_request:\n    paths: [none/**]\n" + run, red),
            ("has a paths filter on one line", "on:\n  pull_request: {paths: [none/**]}\n" + run, red),
            ("runs on main too", "on:\n  pull_request:\n  push: {branches: [main]}\n" + run, []),
            ("has a job that never runs", "on: pull_request\n" + run.replace("    steps:", "    if: false\n    steps:"), red),
            ("has an if: of another kind", "on: pull_request\n" + run.replace("    steps:", "    if: github.actor == 'x'\n    steps:"), red),
            ("names the suite only in a comment", "on: pull_request\n" + run.replace("run: ", "run: x\n        # "), red),
            ("asks an earlier job", "on: pull_request\n" + run.replace("    steps:", "    if: needs.changes.outputs.engine == 'true'\n    steps:"), []),
            ("has a step that always runs", "on: pull_request\n" + run.replace("    steps:", "    if: always()\n    steps:"), []),
            ("compares with another word", "on: pull_request\n" + run.replace("      - ", "      - if: steps.x.outputs.y == 'never'\n        "), red),
            ("has a job that compares with another word",
             "on: pull_request\n" + run.replace("    steps:", "    if: needs.x.outputs.y == 'never'\n    steps:"), red),
            ("runs the file in pwsh", "on: pull_request\n" + run.replace("shell: powershell", "shell: pwsh").replace("powershell.exe -File ", "& ./"), red),
            ("asks an earlier step", "on: pull_request\n" + run.replace("      - ", "      - if: steps.x.outputs.y == 'true'\n        "), []),
            ("only prints the name", "on: pull_request\n" + run.replace("powershell.exe -File", "echo"), red),
            ("names it beside another start", "on: pull_request\n" + run.replace("powershell.exe -File", "& git status; $x ="), red),
            ("starts it by a variable", "on: pull_request\n" + run.replace(
                "run: powershell.exe -File tests/Batch.ps1", "run: |\n          foreach ($f in 'tests/Batch.ps1') { & powershell.exe -File $f }"), []),
            ("starts another file", "on: pull_request\n" + run.replace("Batch", "Other") + "      - run: ls tests/Batch.ps1\n", red),
            ("cannot fail", "on: pull_request\n" + run.replace("      - ", "      - continue-on-error: true\n        "), red),
            ("has powershell as the default shell", "on: pull_request\ndefaults:\n  run:\n    shell: powershell\n" + run.replace(
                "shell: powershell\n        run: powershell.exe -File ", "run: |\n          & ./"), []),
            ("runs on powershell", "on: pull_request\n" + run, [])):
        case(f"by: a workflow that {name}", want, files={LIST: by, ".github/workflows/w.yml": text})
    pattern_cases(root, case)


def text_cases(case):
    """The text of a shell, Python or PowerShell program is no proof that a job starts a suite.

    Args:
        case: the case function of self_test().
    """
    red, mine = ["PS51-NO-RUN"], {"tests/ps/Test-A.ps1": ". ./Lib.ps1\n./Solo.ps1\n"}
    case("text: a suite that nothing starts", red, files={**mine, "tests/Lost.ps1": "1\n"})
    start = 'PS=powershell.exe\n"$PS" -File tests/Lost.ps1\n'
    for name, text in (("starts it", start), ("skips it in CI", '[ "$CHECK_PS_BY_PS51" = 1 ] || {\n' + start + "}\n"),
                       ("starts another file", "powershell.exe -File other.ps1\npwsh -File tests/Lost.ps1\n")):
        for local in ("bash tests/go.sh\n", '[ "$CHECK_PS_BY_PS51" = 1 ] || bash tests/go.sh\n'):
            case(f"text: a shell script {name}; {local.strip()}", red, files={"tests/go.sh": text, "scripts/check.local.sh": local})
    case("text: a line of the old type for a shell script", ["PS51-LIST", "PS51-NO-RUN"], files={LIST: "tests/Batch.ps1\nruns: tests/go.sh tests/Lost.ps1\n"})
    case("text: a line of the old type for a PowerShell script", ["PS51-LIST", "PS51-NO-RUN"], files={
        "tests/Run.ps1": "gci -Filter 'L*.ps1'\n", LIST: "tests/Batch.ps1\ntests/Run.ps1\nruns: tests/Run.ps1 tests/L*.ps1\n"})
    case("text: a Python test starts it", red, files={
        LIST: "tests/Batch.ps1\ntests/Run.ps1\n",
        "tests/test_a.py": 'PS = "powershell.exe" if os.name == "nt" else "pwsh"\nrun([PS, "-File", "tests/Lost.ps1"])\n'})
    case("text: the list starts it", [], files={LIST: "tests/Batch.ps1\ntests/Run.ps1\ntests/Lost.ps1\n"})


def pattern_cases(root, case):
    """Test a runner that finds its suites by a pattern.

    Args:
        root: The test repo.
        case: The function that checks one case.
    """
    runner = {"tests/ps/Test-A.ps1": ". ./Lib.ps1\n$x = Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.Tests.ps1' -File\n"}
    case("a suite that a runner finds by its pattern", [], files={**runner, "tests/ps/New.Tests.ps1": "1\n"})
    case("a suite in another folder than the pattern", ["PS51-NO-RUN"], files={"tests/New.Tests.ps1": "1\n"})
    (root / "tests/New.Tests.ps1").unlink()
    (root / "tests/ps/New.Tests.ps1").unlink()


def self_test():
    """Plant each fault in a temporary repo and look for its finding.

    Returns:
        0 when every case gives the expected findings, else 1.
    """
    # a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)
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
        list_cases(case, root)
        case("a Python test that starts only pwsh", ["PS51-EXE"], files={"tests/test_a.py": 'run(["pwsh", "-File", "x"])\n'})
        case("a Python test that sets a name to pwsh", ["PS51-EXE"], files={"tests/test_a.py": 'PS = "pwsh"\nrun([PS, "-File", "x"])\n'})
        case("a Python test that uses powershell.exe on Windows", [],
             files={"tests/test_a.py": 'PS = "powershell.exe" if os.name == "nt" else "pwsh"\nrun([PS, "-File", "x"])\n'})
        for start in ("$p = (Get-Command pwsh).Source; & $p -File x", "& 'pwsh' -File x", "$x = pwsh -NoProfile -File x"):
            case(f"a PowerShell test that starts only pwsh: {start}", ["PS51-EXE"], files={"tests/ps/Test-A.ps1": f". ./Lib.ps1\n{start}\n"})
        case("a PowerShell test that names both programs, and pwsh in a comment", [], files={
            "tests/ps/Test-A.ps1": ". ./Lib.ps1\n$p = $(if ($core) { 'pwsh' } else { 'powershell.exe' })\n",
            "tests/ps/Lib.ps1": "1   # pwsh -File x\n"})
        (root / "tests/ps/Lib.ps1").write_text("1\n")
        case("a suite that is named only in a comment", ["PS51-NO-RUN"],
             files={
            "tests/ps/Test-A.ps1": ". ./Lib.ps1\n# left out: Solo.ps1\n", "tests/ps/Solo.ps1": "1\n", LIST: "tests/Batch.ps1\n"})
        case("a suite that is named only in a message", ["PS51-NO-RUN"],
             files={"tests/ps/Test-A.ps1": ". ./Lib.ps1\nWrite-Host 'run Solo.ps1 by hand'\n"})
        for note in ("1   # not Solo.ps1", "echo 'run Solo.ps1 by hand'"):
            case(f"a suite that is named only in: {note}", ["PS51-NO-RUN"], files={"tests/ps/Test-A.ps1": f". ./Lib.ps1\n{note}\n"})
        text_cases(case)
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
