#!/usr/bin/env python3
"""Self-test of the "Docs only?" step and the job skip in the reusable ps51 and local-checks workflows, and of scripts/docs_only.sh.

Runs the step's bash block (taken from each workflow file; the blocks must match except for the SKIP line) in a small temporary git
repo for each case and reads the docs_only value it writes to GITHUB_OUTPUT. The base commit of a case holds this repo's
scripts/docs_only.sh (the one detector), so the cases test the detector as the step runs it: the copy of the PR base, never the PR's.
Plans: docs/plans/2026-12-16-docs-only-ci.md, docs/plans/2026-12-17-simple-fleet-checks.md (PR 3),
docs/plans/2026-12-19-docs-only-job-skip.md (ps51: the heavy job is skipped; the light job runs the guards). local-checks is
one job with no job-level if:; run_plan() works out which of its steps run, and the job's result, for each kind of pull request.
Network: none (a lock case fetches from a local kit repo: url.insteadOf). Writes: temporary folders only. Credentials: none.
Prevents: a change to the step or the detector that skips the heavy CI steps for a pull request that changes code or rule
files, or that lets a pull request choose its own detector.
"""
import os
import re
import subprocess
import sys
import tempfile

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for _name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(_name, None)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOWS = [".github/workflows/reusable-ps51.yml", ".github/workflows/reusable-local-checks.yml"]
DETECTOR = "scripts/docs_only.sh"
with open(os.path.join(ROOT, DETECTOR), encoding="utf-8") as _fh:
    REAL_DETECTOR = _fh.read()


def parse_steps(lines):
    """The steps in a job's step lines, as dicts: name, id, if, continue-on-error, run, raw (the step's own lines)."""
    out, cur, run = [], None, None
    for ln in lines:
        if ln.startswith("      #") or (ln and not ln.startswith("      ")):
            if run is not None:
                cur["run"] = "\n".join(run).rstrip("\n") + "\n"
            run = None
            continue
        if ln.startswith("      - "):
            if run is not None:
                cur["run"] = "\n".join(run).rstrip("\n") + "\n"
            cur, run = {"raw": [ln]}, None
            out.append(cur)
            ln = "        " + ln[8:]
        elif cur is None:
            continue
        else:
            cur["raw"].append(ln)
        if run is not None:
            if ln.startswith("          ") or not ln.strip():
                run.append(ln[10:])
                continue
            cur["run"] = "\n".join(run).rstrip("\n") + "\n"
            run = None
        if ln.startswith("        ") and not ln.startswith("         "):
            key, _, val = ln.strip().partition(":")
            if key == "run" and val.strip() == "|":
                run = []
            elif key in ("name", "id", "if", "continue-on-error"):
                cur[key] = val.strip()
    if run is not None:
        cur["run"] = "\n".join(run).rstrip("\n") + "\n"
    return out


def jobs(path):
    """The jobs of a workflow file, read as text (no YAML module on the CI runner): {job id: {"head": the job's lines
    before steps:, stripped, "steps": parse_steps of its step lines}}."""
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    out, job, in_steps = {}, None, False
    for ln in lines[lines.index("jobs:") + 1:]:
        m = re.match(r"^  ([A-Za-z0-9_-]+):$", ln)
        if m:
            job, in_steps = m.group(1), False
            out[job] = {"head": [], "lines": []}
        elif job is None:
            continue
        elif in_steps:
            out[job]["lines"].append(ln)
        elif ln == "    steps:":
            in_steps = True
        elif ln.startswith("    "):
            out[job]["head"].append(ln.strip())
    return {j: {"head": v["head"], "steps": parse_steps(v["lines"])} for j, v in out.items()}


def steps(path, job=None):
    """The steps of one job (job=None: of all jobs, in file order)."""
    js = jobs(path)
    return js[job]["steps"] if job else [x for j in js.values() for x in j["steps"]]


PS51, LOCAL = WORKFLOWS
# ps51: a light job, then the heavy job that is skipped on a docs-only change (plan 2026-12-19).
LIGHT = {PS51: ("ps51-light", "ps51")}


def step_block(path):
    """Return the shell text of the step "Docs only?" (id: docs) of a workflow."""
    for step in steps(path):
        if step.get("id") == "docs":
            return step["run"]
    raise AssertionError(f"{path}: no step with id: docs")


# The heavy steps that a draft pull request with draft_fast skips (plan 2026-12-17-ci-load.md K5).
DRAFT_SKIPPED = {
    ".github/workflows/reusable-ps51.yml": {
        "Scan paste bundles with Windows Defender and PS 5.1 parser",
        "Parse PowerShell scripts and run pinned PSScriptAnalyzer 1.23.0",
        "Verify FIPS-banned *Managed classes throw (NIPR-FIPS)",
        "Fill the Anax engine cache",
        "Run PS 5.1 unit tests and WebBridge loopback HTTP contract tests",
        "Check the suite list and the PnP calls (Windows PowerShell 5.1)",
        "Fail the job when the Anax cache step failed",
    },
}
LIGHT_GUARD = "Content check of files and commits (fails when the name denylist is missing)"   # ps51-light, on every pull request
# local-checks: the order of its named steps. The guards come before the first step that runs code of the pull request.
LOCAL_ORDER = [
    "Keep repository line endings", "Put Git for Windows bash on PATH", "Docs only?", "The python3 name", "Gitleaks (working tree)",
    "PR guard (size, acceptance criteria, review line)", "Python venv, pinned tools and the python3 name",
    "Tool versions (one line each; a missing tool is a SKIP, not a failure)", "Draft PR?",
    'Kit package (package mode only; else it prints "not used")',
    "Playwright for the repo tests (only a repo with tests/playwright.lock)", "Repo checks",
    "Playwright WebUI matrix and stress gate (only a repo that has the gate)", "Bandit (medium severity and higher)",
]
HEAVY = set(LOCAL_ORDER[-2:])   # the steps that a docs-only change and a draft with draft_fast leave out
GITLEAKS, PR_GUARD = LOCAL_ORDER[4], LOCAL_ORDER[5]
# (name, event, the "Docs only?" output, the "Draft PR?" output, steps that fail, steps left out, result of the job)
PLANS = [
    ("a ready pull request", "pull_request", "false", "false", (), set(), "success"),
    ("a docs-only change", "pull_request", "true", "false", (), HEAVY, "success"),
    ("a draft with draft_fast", "pull_request", "false", "true", (), HEAVY, "success"),
    ("a docs-only draft", "pull_request", "true", "true", (), HEAVY, "success"),
    ("a run by hand", "workflow_dispatch", "false", "false", (), {PR_GUARD}, "success"),
    ("gitleaks fails: every later step still runs, the job is red", "pull_request", "false", "false", (GITLEAKS,), set(), "failure"),
    ("gitleaks fails on a docs-only change", "pull_request", "true", "false", (GITLEAKS,), HEAVY, "failure"),
    ("the PR guard only warns", "pull_request", "false", "false", (PR_GUARD,), set(), "success"),
    ("Repo checks fails", "pull_request", "false", "false", ("Repo checks",), set(), "failure"),
    ("Repo checks fails on a docs-only change", "pull_request", "true", "false", ("Repo checks",), HEAVY, "failure"),
    ("the docs step fails: a full run, and red", "pull_request", "", "false", ("Docs only?",), set(), "failure"),
]


def run_plan(job_steps, event, docs, draft, failing):
    """Work out one run of a job as GitHub does: a step with no if: runs only while no step failed; else its if: decides.

    Args:
        job_steps: the steps of the job (parse_steps).
        event: github.event_name.
        docs: the docs_only output of the step "Docs only?".
        draft: the fast output of the step "Draft PR?".
        failing: the names of the steps that fail when they run.

    Returns:
        (names of the steps that did not run, "success" or "failure").
    """
    values = {"github.event_name": event, "steps.docs.outputs.docs_only": docs, "steps.draft.outputs.fast": draft}
    red, left_out = False, set()
    for step in job_steps:
        name, cond = step.get("name", step["raw"][0].strip()), step.get("if", "")
        text = cond.removeprefix("${{").removesuffix("}}").strip()
        runs = True if "cancelled()" in text or "always()" in text else not red
        for term in (t.strip() for t in text.split("&&")) if text else ():
            if term in ("!cancelled()", "always()"):
                continue
            m = re.fullmatch(r"([\w.]+) (==|!=) '([^']*)'", term)
            if not m or m.group(1) not in values:
                raise AssertionError(f"{name}: this test cannot read the if: term {term!r}")
            runs = runs and (values[m.group(1)] == m.group(3)) == (m.group(2) == "==")
        if not runs:
            left_out.add(name)
        elif name in failing and step.get("continue-on-error") != "true":
            red = True
    return left_out, "failure" if red else "success"


def local_checks_cases():
    """Check the layout of the one job local-checks.

    Returns:
        The count of failed cases.
    """
    fails, js = 0, jobs(LOCAL)

    def ok(label, good):
        """Print one result and count a failure."""
        nonlocal fails
        fails += not good
        print(f"{'ok  ' if good else 'FAIL'} reusable-local-checks.yml: {label}")
    ok("one job, local-checks", list(js) == ["local-checks"])
    job = js["local-checks"]
    ok("the job has no if:, needs: or continue-on-error, so the required check is never a skipped job",
       "name: local-checks" in job["head"] and not any(h.startswith(("if:", "needs:", "continue-on-error")) for h in job["head"]))
    names = [x["name"] for x in job["steps"] if "name" in x]
    ok("each step is there once, in order: gitleaks and the PR guard before any step that runs pull-request code"
       + ("" if names == LOCAL_ORDER else f" (got {names})"), names == LOCAL_ORDER)
    soft = [x.get("name") for x in job["steps"] if x.get("continue-on-error")]
    ok(f"only the PR guard has continue-on-error {soft}", soft == [PR_GUARD])
    repo = next(x for x in job["steps"] if x.get("name") == "Repo checks")
    ok("a docs-only change never uses the fast lane of a draft",
       any("DRAFT_FAST: ${{ steps.docs.outputs.docs_only != 'true' && steps.draft.outputs.fast }}" in ln for ln in repo["raw"]))
    line = next((ln for ln in step_block(LOCAL).splitlines() if "SKIP: docs-only change:" in ln), "")
    ok("the SKIP line names the two steps", "the steps Playwright WebUI matrix and Bandit " in line)
    for label, event, docs, draft, failing, want, result in PLANS:
        got = run_plan(job["steps"], event, docs, draft, failing)
        ok(f"{label}: left out {sorted(got[0])}, {got[1]}", got == (want, result))
    return fails


def heavy_if(light):
    """The heavy job's if: (exact text). Fail safe: skipped only when the light job passed and said docs only; a light
    job that failed, timed out or gave no output means a full run."""
    return (f"${{{{ !cancelled() && (needs.{light}.result != 'success' || needs.{light}.outputs.docs_only != 'true') }}}}")


def git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True, env=env).stdout.strip()


def write(repo, path, text):
    os.makedirs(os.path.dirname(os.path.join(repo, path)) or repo, exist_ok=True)
    with open(os.path.join(repo, path), "w", encoding="utf-8") as fh:
        fh.write(text)


def run_case(block, tmp, files, event="pull_request", base=True, rename=None, base_detector=REAL_DETECTOR,
             head_detector=None, lock=None, kit_detector=None, suite=None):
    """suite: the text of tests/Go.Tests.ps1 on the base.

    files: paths the PR adds; rename: (old, new) the PR renames; base_detector: the base's scripts/docs_only.sh (None:
    none); head_detector: the PR's new copy; lock: the base's .check.lock text; kit_detector: a local kit repo holds this
    detector and the base .check.lock names its commit (git fetches it in place of the kit URL; no network). Returns the
    docs_only value."""
    repo = tempfile.mkdtemp(dir=tmp)
    cfg = {}
    if kit_detector is not None:
        kit = tempfile.mkdtemp(dir=tmp)
        git(kit, "init", "-q")
        write(kit, DETECTOR, kit_detector)
        git(kit, "add", "-A")
        git(kit, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "kit")
        lock = '{\n  "commit": "%s",\n  "files": {}\n}\n' % git(kit, "rev-parse", "HEAD")
        cfg = {"GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": f"url.file://{kit}.insteadOf",
               "GIT_CONFIG_VALUE_0": "https://github.com/rhope-ops/archimedes_lever.git",
               "GIT_CONFIG_KEY_1": "protocol.file.allow", "GIT_CONFIG_VALUE_1": "always"}
    git(repo, "init", "-q")
    if base_detector is not None:
        write(repo, DETECTOR, base_detector)
    if lock is not None:
        write(repo, ".check.lock", lock)
    if suite is not None:
        write(repo, "tests/Go.Tests.ps1", suite)
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "base")
    if rename:
        write(repo, rename[0], "x = 1\n")
        git(repo, "add", "-A")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "base2")
    base_sha = git(repo, "rev-parse", "HEAD")
    for f in files:
        write(repo, f, "text\n")
    if head_detector is not None:
        write(repo, DETECTOR, head_detector)
    if rename:
        os.makedirs(os.path.dirname(os.path.join(repo, rename[1])), exist_ok=True)
        git(repo, "mv", rename[0], rename[1])
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "head")
    head_sha = git(repo, "rev-parse", "HEAD")
    out = os.path.join(repo, ".gh_output")
    runner_temp = tempfile.mkdtemp(dir=tmp)
    env = dict(os.environ, EVENT=event, BASE_SHA=base_sha if base else "", HEAD_SHA=head_sha, GITHUB_OUTPUT=out,
               RUNNER_TEMP=runner_temp, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", **cfg)
    subprocess.run(["bash", "-c", block], cwd=repo, env=env, check=True, capture_output=True, text=True)
    with open(out, encoding="utf-8") as fh:
        lines = [ln for ln in fh.read().splitlines() if ln.startswith("docs_only=")]
    assert len(lines) == 1, lines
    return lines[0].split("=", 1)[1]


CASES = [
    ("docs and agent rule .md files", ["docs/plans/x.md", "docs/a.md", ".agents/rules/r.md"], {}, "true"),
    ("AGENTS.md", ["AGENTS.md"], {}, "false"),
    ("docs/rules/*.md", ["docs/rules/x.md"], {}, "false"),
    ("docs/templates/*.md", ["docs/templates/x.md"], {}, "false"),
    ("docs/templates/*.yml", ["docs/templates/x.yml"], {}, "false"),
    ("docs/brand/*.md", ["docs/brand/x.md"], {}, "false"),
    ("docs/account-skills/*.md", ["docs/account-skills/x.md"], {}, "false"),
    ("a .ps1 under docs/", ["docs/x.ps1"], {}, "false"),
    ("a doc and a script", ["docs/a.md", "scripts/x.py"], {}, "false"),
    ("a .md outside docs/ (not README.md or go.md at the root)", ["notes.md"], {}, "false"),
    # Root README.md, LICENSE and go.md and images under docs/ count as docs (the Administrator, 2026-12-19, via the coordinator).
    ("root README.md, LICENSE, go.md and a docs image", ["README.md", "LICENSE", "go.md", "docs/pr-shots/a.png"], {}, "true"),
    ("a README.md below the root", ["scripts/README.md"], {}, "false"),
    ("a go.md below the root", ["rounds/r1/go.md"], {}, "false"),
    ("LICENSE.txt", ["LICENSE.txt"], {}, "false"),
    ("an SVG under docs/ (can hold script)", ["docs/a.svg"], {}, "false"),
    ("an image outside docs/", ["app/logo.png"], {}, "false"),
    ("an image under docs/brand/", ["docs/brand/logo.png"], {}, "false"),
    ("README.md and a script", ["README.md", "scripts/x.py"], {}, "false"),
    # A document that a PowerShell suite reads starts the job ps51: no other job runs the suites.
    ("go.md that a suite reads", ["go.md"], {"suite": "$t = Get-Content (Join-Path $root '..\\go.md') -Raw\n"}, "false"),
    ("README.md that a suite reads, no quotes", ["README.md"], {"suite": "Get-Content $root/readme.md\n"}, "false"),
    ("a docs file that a suite reads", ["docs/a.md", "docs/b.md"], {"suite": "Test-Path 'docs/b.md'\n"}, "false"),
    ("a suite reads all .md files", ["docs/a.md"], {"suite": "Get-ChildItem docs -Filter *.md\n"}, "false"),
    ("a suite asks for the extension .md", ["docs/a.md"], {"suite": "gci docs | ? { $_.Extension -eq '.md' }\n"}, "false"),
    ("a suite asks for \\.md at the end", ["docs/a.md"], {"suite": "gci docs | ? { $_.Name -match '\\.md$' }\n"}, "false"),
    ("a docs name that git prints in quotes", ["docs/caf\u00e9.md"], {}, "false"),
    ("a suite names go.md only in a comment", ["go.md"], {"suite": "  # see go.md\n$x = 1\n"}, "true"),
    ("a suite reads another document", ["go.md"], {"suite": "Get-Content 'README.md', 'cargo.md'\n"}, "true"),
    ("a rename of code into docs/", [], {"rename": ("x.py", "docs/x.md")}, "false"),
    ("no changed files", [], {}, "false"),
    ("not a pull request event", ["docs/a.md"], {"event": "push"}, "false"),
    ("no base sha", ["docs/a.md"], {"base": False}, "false"),
    # The detector comes from the PR base only (plan 2026-12-17, PR 3); every failure is a full run.
    ("no detector on the base", ["docs/a.md"], {"base_detector": None}, "false"),
    ("the PR's own detector says true", ["scripts/x.py"], {"head_detector": "echo true\n"}, "false"),
    ("the PR adds a detector the base lacks", ["docs/a.md"], {"base_detector": None, "head_detector": "echo true\n"}, "false"),
    ("a base detector that prints more than true", ["docs/a.md"], {"base_detector": "echo true; echo true\n"}, "false"),
    ("a base detector that fails", ["docs/a.md"], {"base_detector": "echo true; exit 1\n"}, "false"),
    ("a base .check.lock with no valid commit", ["docs/a.md"], {"lock": '{"commit": "xyz"}\n'}, "false"),
    # An app: the base .check.lock names a kit commit; the detector comes from that commit only.
    ("lock: the kit commit's detector, docs only", ["docs/a.md"], {"base_detector": None, "kit_detector": REAL_DETECTOR}, "true"),
    ("lock: the kit commit's detector, code", ["scripts/x.py"], {"base_detector": None, "kit_detector": REAL_DETECTOR}, "false"),
    ("lock: the PR's own detector says true", ["scripts/x.py"],
     {"base_detector": None, "kit_detector": REAL_DETECTOR, "head_detector": "echo true\n"}, "false"),
    ("lock: the base tree's detector is not used", ["docs/a.md"], {"kit_detector": "echo false\n"}, "false"),
    ("lock: the kit commit has no detector", ["docs/a.md"], {"kit_detector": ""}, "false"),
]


OPTED = ("on:\n  pull_request:\n    types: [opened, synchronize, reopened, ready_for_review]\n  workflow_dispatch:\n"
         "jobs:\n  r:\n    with:\n      draft_fast: true\n")
NO_READY = "on: [pull_request]\njobs:\n  r:\n    with:\n      draft_fast: true\n"
# (name, base caller, head caller, DRAFT_FAST input, IS_DRAFT, want fast)
DRAFT_CASES = [
    ("base and head opted in, draft", OPTED, OPTED, "true", "true", "true"),
    ("not a draft (or a re-run)", OPTED, OPTED, "true", "false", "false"),
    ("input off", OPTED, OPTED, "false", "true", "false"),
    ("base lacks ready_for_review", NO_READY, OPTED, "true", "true", "false"),
    ("head drops ready_for_review", OPTED, NO_READY, "true", "true", "false"),
    ("ready_for_review only under pull_request_target", OPTED.replace("  pull_request:\n", "  pull_request_target:\n", 1)
     + "  pull_request:\n", OPTED, "true", "true", "false"),
    ("types as a list, with a comment", "on:\n  pull_request:\n    types:\n      - opened\n      - ready_for_review\n"
     "jobs:\n  r:\n    with:\n      draft_fast: true  # on\n", OPTED, "true", "true", "true"),
    ("draft_fast as an expression", OPTED.replace("draft_fast: true", "draft_fast: ${{ true }}"), OPTED, "true", "true", "false"),
]


def draft_block(path):
    return next(x["run"] for x in steps(path) if x.get("name") == "Draft PR?")


def run_draft_case(block, tmp, base, head, draft_fast, is_draft):
    """Run the Draft PR? step in a temp repo whose base and head commits hold the given caller files."""
    repo = tempfile.mkdtemp(dir=tmp)
    git(repo, "init", "-q")
    shas = []
    for text in (base, head):
        write(repo, ".github/workflows/ps51.yml", text)
        git(repo, "add", "-A")
        git(repo, "-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x")
        shas.append(git(repo, "rev-parse", "HEAD").strip())
    out = os.path.join(repo, "out.txt")
    env = dict(os.environ, GITHUB_OUTPUT=out, DRAFT_FAST=draft_fast, IS_DRAFT=is_draft, BASE_SHA=shas[0],
               HEAD_SHA=shas[1], WF_REF="o/r/.github/workflows/ps51.yml@refs/pull/1/merge")
    subprocess.run(["bash", "-c", block], cwd=repo, env=env, capture_output=True, text=True, check=False)
    with open(out, encoding="utf-8") as fh:
        return fh.read().strip().removeprefix("fast=")


def bandit_probe_case():
    """The Bandit step's pip probe (final review, 2026-12-18): with a help text that names --python early and goes on
    (a pipe into grep -q could break under pipefail) and a Windows-style path that ends in CRLF, the probe takes the new
    path and the base Python path has no CR. Runs the step's own lines, from pip_help= to the CR strip, in bash."""
    step = next(x for x in steps(".github/workflows/reusable-local-checks.yml") if x.get("name", "").startswith("Bandit"))
    lines = step["run"].splitlines()
    i = next(n for n, ln in enumerate(lines) if ln.startswith("pip_help="))
    j = next(n for n, ln in enumerate(lines) if ln.startswith("  base=\"${base%"))
    probe = "\n".join(["set -euo pipefail", *lines[i:j + 1], 'printf "base=[%s]\\n" "$base"', "fi"])
    with tempfile.TemporaryDirectory() as tmp:
        fake = os.path.join(tmp, "python3")
        with open(fake, "w", encoding="utf-8") as fh:
            fh.write('#!/bin/sh\ncase "$*" in\n*"pip install --help"*) echo "  --python <python>  x"; seq 1 300000;;\n'
                     '*) printf "/opt/py/python.exe\\r\\n";;\nesac\n')
        os.chmod(fake, 0o700)  # owner only
        env = dict(os.environ, PATH=tmp + os.pathsep + os.environ.get("PATH", ""))
        out = subprocess.run(["bash", "-c", probe], capture_output=True, text=True, env=env).stdout
    ok = out.strip() == "base=[/opt/py/python.exe]"
    print(f"{'ok  ' if ok else 'FAIL'} reusable-local-checks.yml Bandit probe: new path, no CR in the base path (got {out.strip()!r})")
    return not ok


def main():
    blocks = [step_block(p) for p in WORKFLOWS]
    fails = 0
    # CLM is off (the Administrator, 2026-12-18), but app callers still pass clm_tests: the input stays until they relock.
    with open(os.path.join(ROOT, ".github/workflows/reusable-ps51.yml"), encoding="utf-8") as fh:
        ok = re.search(r"^      clm_tests:\n        description: [^\n]*\n        type: string\n", fh.read(), re.M) is not None
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} reusable-ps51.yml keeps the deprecated clm_tests input (app callers pass it)")
    ps_light, ps = (steps(".github/workflows/reusable-ps51.yml", j) for j in LIGHT[".github/workflows/reusable-ps51.yml"])
    # The content check runs once, in ps51-light, on every pull request, and a finding fails that job (no
    # continue-on-error: else a docs-only finding would leave ps51-light green and skip ps51).
    cc = [x for x in steps(".github/workflows/reusable-ps51.yml") if x.get("id") == "content"]
    ok = len(cc) == 1 and cc[0] in ps_light and not cc[0].get("continue-on-error") and not cc[0].get("if")
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} reusable-ps51.yml: the content step runs once, in ps51-light, with no if: and no continue-on-error")
    # A content finding does not skip the PS 5.1 steps (the Administrator, 2026-12-18): ps51 then runs in full and its
    # last step makes the required check red.
    cache = [x for x in ps if x.get("id") == "anax_cache"]
    ok = len(cache) == 1 and "needs.ps51-light.result == 'success'" in cache[0].get("if", "")
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} reusable-ps51.yml: the token step (anax_cache) does not run after a content finding")
    gate = ps[-1] if ps else {}
    ok = (gate.get("name") == "Fail the job when the content check failed"
          and gate.get("if") == "${{ !cancelled() && needs.ps51-light.result != 'success' }}" and "exit 1" in gate.get("run", ""))
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} reusable-ps51.yml: the last step of ps51 fails the job when ps51-light failed")
    # The blocks differ only in the SKIP line that names what each workflow leaves out.
    same = [[ln for ln in b.splitlines() if "SKIP: docs-only change" not in ln] for b in blocks]
    if same[0] != same[1]:
        print("FAIL the two workflows hold different 'Docs only?' blocks")
        fails += 1
    fails += local_checks_cases()
    for path, (light, heavy) in LIGHT.items():
        js = jobs(path)
        # The job order, the heavy job's needs: and if:, and the light job's output; the light job has no job-level
        # continue-on-error or if: (either could report it as passed or skipped while a guard did not pass).
        ok = (list(js) == [light, heavy] and f"needs: {light}" in js[heavy]["head"]
              and f"if: {heavy_if(light)}" in js[heavy]["head"]
              and "docs_only: ${{ steps.docs.outputs.docs_only }}" in js[light]["head"]
              and not any(h.startswith(("continue-on-error", "if:")) for h in js[light]["head"]))
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: {heavy} needs {light} and is skipped only on its docs_only output")
        # No heavy step reads the docs flag (the job skip replaces the step skips).
        got = [x.get("name", "") for x in js[heavy]["steps"] if "steps.docs" in x.get("if", "")]
        ok = not got
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: no step of {heavy} reads the docs flag" + ("" if ok else f" ({got})"))
        # In the light job no step reads the docs flag; the guard runs always and fails on a finding.
        got = {x.get("name", "") for x in js[light]["steps"] if "steps.docs" in x.get("if", "")}
        fails += bool(got)
        print(f"{'ok  ' if not got else 'FAIL'} {os.path.basename(path)}: {light}: no step reads the docs flag {sorted(got)}")
        all_g = [x for x in steps(path) if x.get("name") == LIGHT_GUARD]
        ok = (len(all_g) == 1 and all_g[0] in js[light]["steps"] and not all_g[0].get("continue-on-error")
              and all_g[0].get("if", "") in ("", "${{ !cancelled() }}"))
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: '{LIGHT_GUARD}' runs once, in {light}, always, and fails on a finding")
    for path, block in zip(LIGHT, blocks[:1], strict=True):
        line = next((ln for ln in block.splitlines() if "SKIP: docs-only change:" in ln), "")
        ok = f"SKIP: docs-only change: the job {LIGHT[path][1]} " in line
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: SKIP line names the skipped job")
    # Draft fast lane (plan 2026-12-17-ci-load.md K5): the draft gate sits on exactly the heavy skip list, so the
    # content check, gitleaks and the PR guard always run.
    for path in LIGHT:
        fast = {x.get("name", "") for x in steps(path) if "steps.draft.outputs.fast != 'true'" in x.get("if", "")}
        ok = fast == DRAFT_SKIPPED[path]
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: draft gate on exactly the draft skip list"
              + ("" if ok else f" (extra {sorted(fast - DRAFT_SKIPPED[path])}, missing {sorted(DRAFT_SKIPPED[path] - fast)})"))
    # check.sh's docs-only path rule is the detector's rule (plan 2026-12-17, PRs 1 and 3); the workflows hold no copy.
    with open(os.path.join(ROOT, "scripts/check.sh"), encoding="utf-8") as fh:
        sh = fh.read()
    rules = ["'^((docs/|\\.agents/rules/).*\\.md|docs/.*\\.(png|jpe?g|gif|webp)|README\\.md|LICENSE|go\\.md)$'",
             "'^docs/(brand|account-skills|templates|rules)/'"]
    ok = all(r in sh and r in REAL_DETECTOR for r in rules) and not any(r in b for r in rules for b in blocks)
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} check.sh and scripts/docs_only.sh hold the same path rule; the workflows hold no copy")
    # The step runs the trusted copy ("$det"), never the PR's scripts/docs_only.sh.
    for path, block in zip(WORKFLOWS, blocks, strict=True):
        runs_pr_copy = re.search(r"(bash|sh|source|\.)\s+[\"']?\.?/?scripts/docs_only\.sh", block)
        ok = 'bash "$det" "$BASE_SHA" "$HEAD_SHA"' in block and not runs_pr_copy
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: runs the base copy of the detector, not the PR's")
    with tempfile.TemporaryDirectory() as tmp:
        for path, block in zip(WORKFLOWS, blocks, strict=True):
            for name, files, kw, want in CASES:
                got = run_case(block, tmp, files, **kw)
                ok = got == want
                fails += not ok
                print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: {name}: docs_only={got} (want {want})")
    with tempfile.TemporaryDirectory() as tmp:
        for path in WORKFLOWS:
            block = draft_block(path)
            for name, base, head, inp, draft, want in DRAFT_CASES:
                got = run_draft_case(block, tmp, base, head, inp, draft)
                ok = got == want
                fails += not ok
                print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: Draft PR?: {name}: fast={got} (want {want})")
    fails += bandit_probe_case()
    print("DOCS-ONLY SELF-TEST " + ("PASS" if not fails else "FAIL"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
