#!/usr/bin/env python3
"""Self-test of the "Docs only?" step and the job skip in the reusable ps51 and local-checks workflows, and of scripts/docs_only.sh.

Runs the step's bash block (taken from each workflow file; the blocks must match except for the SKIP line) in a small temporary git
repo for each case and reads the docs_only value it writes to GITHUB_OUTPUT. The base commit of a case holds this repo's
scripts/docs_only.sh (the one detector), so the cases test the detector as the step runs it: the copy of the PR base, never the PR's.
Plans: docs/plans/2026-12-16-docs-only-ci.md, docs/plans/2026-12-17-simple-fleet-checks.md (PR 3),
docs/plans/2026-12-19-docs-only-job-skip.md. ps51 and local-checks are each one job with no job-level if:; run_plan() works
out which steps run, and the job's result, for each kind of pull request.
Network: none (a lock case fetches from a local kit repo: url.insteadOf; a stand-in for the GitHub API listens on
127.0.0.1). Writes: temporary folders only. Credentials: none.
Prevents: a change to the step or the detector that skips the heavy CI steps for a pull request that changes code or rule
files, or that lets a pull request choose its own detector.
"""
import hashlib
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading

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


def step_block(path):
    """Return the shell text of the step "Docs only?" (id: docs) of a workflow."""
    for step in steps(path):
        if step.get("id") == "docs":
            return step["run"]
    raise AssertionError(f"{path}: no step with id: docs")


# The heavy steps that a draft pull request with draft_fast skips (plan 2026-12-17-ci-load.md K5).
CONTENT = "Content check of files and commits (fails when the name denylist is missing)"
CACHE, CACHE_GATE = "Fill the Anax engine cache", "Fail the job when the Anax cache step failed"
LAST, KEEP = "Read the list of the last green run", ("Keep the list of the tested files", "Save the list")
# ps51: the order of its named steps. The detector and the content check come before any step that runs pull-request code.
PS51_ORDER = [
    "Keep repository line endings", "Put Git for Windows bash on PATH", LAST, "Docs only?", CONTENT, "Draft PR?",
    "Scan paste bundles with Windows Defender and PS 5.1 parser",
    "Parse PowerShell scripts and run pinned PSScriptAnalyzer 1.23.0",
    "Verify FIPS-banned *Managed classes throw (NIPR-FIPS)", CACHE,
    "Run PS 5.1 unit tests and WebBridge loopback HTTP contract tests", "Every test file ran ${{ steps.docs.outputs.tree }}",
    "Check the suite list and the PnP calls (Windows PowerShell 5.1)", CACHE_GATE, *KEEP,
]
PS51_HEAVY = set(PS51_ORDER[6:])
# The same columns as PLANS.
PS51_PLANS = [
    ("a ready pull request", "pull_request", "false", "false", (), {CACHE_GATE}, "success"),
    ("a docs-only change", "pull_request", "true", "false", (), PS51_HEAVY, "success"),
    ("a draft with draft_fast", "pull_request", "false", "true", (), PS51_HEAVY, "success"),
    ("a run by hand keeps no list", "workflow_dispatch", "false", "false", (), {LAST, CACHE_GATE, *KEEP}, "success"),
    ("no answer of the GitHub cache", "pull_request", "false", "false", (LAST, KEEP[1]), {CACHE_GATE}, "success"),
    ("a content finding: the PS 5.1 steps run, the token step does not, and red", "pull_request", "false", "false",
     (CONTENT,), {CACHE, CACHE_GATE}, "failure"),
    ("a content finding on a docs-only change", "pull_request", "true", "false", (CONTENT,), PS51_HEAVY, "failure"),
    ("the cache step fails: the tests run, and red", "pull_request", "false", "false", (CACHE, CACHE_GATE), set(), "failure"),
    ("a PS 5.1 test fails", "pull_request", "false", "false", (PS51_ORDER[10],), {PS51_ORDER[11], CACHE_GATE}, "failure"),
    ("the docs step fails: a full run, no token step, and red", "pull_request", "", "false", ("Docs only?",),
     {CONTENT, CACHE, PS51_ORDER[11], CACHE_GATE}, "failure"),
]
RERUN = "A run after a time-out needs a cause"
# local-checks: the order of its named steps. The guards come before the first step that runs code of the pull request.
LOCAL_ORDER = [
    "Keep repository line endings", "Put Git for Windows bash on PATH", "Docs only?", "The python3 name", RERUN, "Gitleaks (working tree)",
    "PR guard (size, acceptance criteria, review line)", "Python venv, pinned tools and the python3 name",
    "Tool versions (one line each; a missing tool is a SKIP, not a failure)", "Draft PR?",
    'Kit package (package mode only; else it prints "not used")',
    "Playwright for the repo tests (only a repo with tests/playwright.lock)", "Repo checks",
    "Playwright WebUI matrix and stress gate (only a repo that has the gate)", "Bandit (medium severity and higher)",
]
HEAVY = set(LOCAL_ORDER[-2:])   # the steps that a docs-only change and a draft with draft_fast leave out
GITLEAKS, PR_GUARD = LOCAL_ORDER[5], LOCAL_ORDER[6]
STOPPED = {LOCAL_ORDER[7], *LOCAL_ORDER[10:]}   # the steps that a run after a time-out with no cause leaves out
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
    ("a time-out with no cause: no heavy step, and red", "pull_request", "false", "false", (RERUN,), STOPPED, "failure"),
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
    values = {"github.event_name": event, "github.run_attempt": "1", "steps.keep.outputs.have": "", "steps.docs.outputs.docs_only": docs, "steps.draft.outputs.fast": draft,
              "steps.rerun.outputs.stop": "", "steps.docs.outputs.parts": "full" if docs else ""}
    values |= {f"steps.{x['id']}.outcome": "skipped" for x in job_steps if "id" in x}
    red, left_out = False, set()
    for step in job_steps:
        name, cond = step.get("name", step["raw"][0].strip()), step.get("if", "")
        text = re.sub(r"\(hashFiles.*\)(?= &&)", "always()", cond.removeprefix("${{").removesuffix("}}").strip())   # the app has the files
        runs = True if "cancelled()" in text or "always()" in text else not red
        for term in (t.strip() for t in text.split("&&")) if text else ():
            if term in ("!cancelled()", "always()", "success()"):
                continue
            m = re.fullmatch(r"([\w.]+) (==|!=) '([^']*)'", term)
            if not m or m.group(1) not in values:
                raise AssertionError(f"{name}: this test cannot read the if: term {term!r}")
            runs = runs and (values[m.group(1)] == m.group(3)) == (m.group(2) == "==")
        if not runs:
            left_out.add(name)
            continue
        values[f"steps.{step.get('id', '-')}.outcome"] = "failure" if name in failing else "success"
        if name == RERUN and name in failing:
            values["steps.rerun.outputs.stop"] = "true"
        if name == KEEP[0]:
            values["steps.keep.outputs.have"] = "true"
        red = red or (name in failing and step.get("continue-on-error") != "true")
    return left_out, "failure" if red else "success"


def one_job_cases(path, order, soft, plans, says):
    """Check the layout of a workflow that is one job.

    Args:
        path: the workflow file; its one job has the name of the file without "reusable-".
        order: the names of its named steps, in order.
        soft: the names of the steps that may have continue-on-error.
        plans: the runs to work out (PLANS, PS51_PLANS).
        says: the text of the SKIP line of a docs-only change.

    Returns:
        The count of failed cases.
    """
    fails, js, name = 0, jobs(path), os.path.basename(path).removeprefix("reusable-").removesuffix(".yml")

    def ok(label, good):
        """Print one result and count a failure."""
        nonlocal fails
        fails += not good
        print(f"{'ok  ' if good else 'FAIL'} {os.path.basename(path)}: {label}")
    ok(f"one job, {name}", list(js) == [name])
    job = js[name]
    ok("the job has no if:, needs: or continue-on-error, so the required check is never a skipped job",
       f"name: {name}" in job["head"] and not any(h.startswith(("if:", "needs:", "continue-on-error")) for h in job["head"]))
    names = [x["name"] for x in job["steps"] if "name" in x]
    ok("each step is there once, in order: the guards before any step that runs pull-request code"
       + ("" if names == order else f" (got {names})"), names == order)
    got = [x.get("name") for x in job["steps"] if x.get("continue-on-error")]
    ok(f"only these steps have continue-on-error {got}", got == soft)
    line = next((ln for ln in step_block(path).splitlines() if "SKIP: docs-only change:" in ln), "")
    ok("the SKIP line names what does not run", says in line)
    for label, event, docs, draft, failing, want, result in plans:
        got = run_plan(job["steps"], event, docs, draft, failing)
        ok(f"{label}: left out {sorted(got[0])}, {got[1]}", got == (want, result))
    return fails


def git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True, env=env).stdout.strip()


def write(repo, path, text):
    os.makedirs(os.path.dirname(os.path.join(repo, path)) or repo, exist_ok=True)
    with open(os.path.join(repo, path), "w", encoding="utf-8") as fh:
        fh.write(text)


def run_case(block, tmp, files, event="pull_request", base=True, rename=None, base_detector=REAL_DETECTOR,
             head_detector=None, lock=None, kit_detector=None, suite=None, special=None, base_ref="main"):
    """suite: the text of tests/Go.Tests.ps1 on the base. special: "link" (go.md becomes a symbolic link) or "delete" (the PR deletes go.md).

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
    if special:
        write(repo, "go.md", "old\n")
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
    if special:
        os.remove(os.path.join(repo, "go.md"))
    if special == "link":
        os.symlink("docs/other.md", os.path.join(repo, "go.md"))
    if rename:
        os.makedirs(os.path.dirname(os.path.join(repo, rename[1])), exist_ok=True)
        git(repo, "mv", rename[0], rename[1])
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "head")
    head_sha = git(repo, "rev-parse", "HEAD")
    out = os.path.join(repo, ".gh_output")
    runner_temp = tempfile.mkdtemp(dir=tmp)
    env = dict(os.environ, EVENT=event, BASE_REF=base_ref, DEFAULT_BRANCH="main", BASE_SHA=base_sha if base else "", HEAD_SHA=head_sha, GITHUB_OUTPUT=out,
               RUNNER_TEMP=runner_temp, ATTEMPT="1", WITH="", RULES="", PREFIX="", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", **cfg)
    subprocess.run(["bash", "-c", block], cwd=repo, env=env, check=True, capture_output=True, text=True)
    with open(out, encoding="utf-8") as fh:
        lines = [ln for ln in fh.read().splitlines() if ln.startswith("docs_only=")]
    assert len(lines) == 1, lines
    return lines[0].split("=", 1)[1]


GO_SUITE = "$t = Get-Content (Join-Path $root '..\\go.md') -Raw\n"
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
    # go.md alone is the short path (the Administrator, 2026-12-30), also when a suite reads it; one more file ends it.
    ("go.md alone, and a suite reads it", ["go.md"], {"suite": GO_SUITE}, "true"),
    ("go.md that a suite reads, and a docs file", ["go.md", "docs/a.md"], {"suite": GO_SUITE}, "false"),
    ("go.md and a script", ["go.md", "scripts/x.py"], {}, "false"),
    ("go.md and a workflow", ["go.md", ".github/workflows/x.yml"], {}, "false"),
    ("go.md and the round script", ["go.md", "rounds/App-round-3.txt"], {}, "false"),
    ("go.md becomes a link", [], {"special": "link"}, "false"),
    ("go.md is deleted", [], {"special": "delete"}, "false"),
    ("README.md that a suite reads, no quotes", ["README.md"], {"suite": "Get-Content $root/readme.md\n"}, "false"),
    ("a docs file that a suite reads", ["docs/a.md", "docs/b.md"], {"suite": "Test-Path 'docs/b.md'\n"}, "false"),
    ("a suite reads all .md files", ["docs/a.md"], {"suite": "Get-ChildItem docs -Filter *.md\n"}, "false"),
    ("a suite asks for the extension .md", ["docs/a.md"], {"suite": "gci docs | ? { $_.Extension -eq '.md' }\n"}, "false"),
    ("a suite asks for \\.md at the end", ["docs/a.md"], {"suite": "gci docs | ? { $_.Name -match '\\.md$' }\n"}, "false"),
    ("a docs name that git prints in quotes", ["docs/caf\u00e9.md"], {}, "false"),
    ("a suite names go.md only in a comment", ["go.md"], {"suite": "  # see go.md\n$x = 1\n"}, "true"),
    ("a suite names go.md only in a help block", ["docs/a.md"], {"suite": "<#\nSee docs/a.md\n#>\n$x = 1\n"}, "true"),
    ("a help block with text beside its end", ["docs/a.md"], {"suite": "<#\nText. #>\ngc docs/a.md\n<#\nx\n#>\n"}, "false"),
    ("a help block that ends before code", ["docs/a.md"], {"suite": "<#\nx\n#> param()\ngc docs/a.md\n<#\nx\n#>\n"}, "false"),
    ("a here-string with an open help mark", ["docs/a.md"], {"suite": "$h = @'\n<#\n'@\ngc docs/a.md\n<#\nx\n#>\n"}, "false"),
    ("two here-strings with help marks and code between", ["docs/a.md"],
     {"suite": "$a = @'\n<#\n'@\ngc docs/a.md\n$b = @'\n#>\n'@\n"}, "false"),
    ("a pull request into another branch", ["docs/a.md"], {"base_ref": "feature"}, "false"),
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


class Api(http.server.BaseHTTPRequestHandler):
    """A stand-in for api.github.com: answers maps the start of a path to a JSON value; any other path is a 403."""
    answers = {}

    def do_GET(self):
        """Answer one request from the map."""
        got = next((v for k, v in self.answers.items() if self.path.startswith("/repos/o/r/" + k)), None)
        self.send_response(403 if got is None else 200)
        self.end_headers()
        self.wfile.write(json.dumps(got).encode())

    def log_message(self, *_args):
        """Say nothing."""


def api_env(url, **more):
    """The environment of a step that reads the stand-in API."""
    return dict(os.environ, GITHUB_API_URL=url, GITHUB_REPOSITORY="o/r", GH_TOKEN="x", GIT_CONFIG_GLOBAL="/dev/null",
                GIT_CONFIG_NOSYSTEM="1", no_proxy="127.0.0.1", NO_PROXY="127.0.0.1", **more)


def commit_files(repo, files):
    """Write files and commit them.

    Args:
        repo: the folder of the repository.
        files: path -> text. None deletes the file; "+x" makes it a program.
    """
    for path, text in files.items():
        if text is None:
            os.remove(os.path.join(repo, path))
        elif text != "+x":
            write(repo, path, text)
    git(repo, "add", "-A")
    for path in (k for k, v in files.items() if v == "+x"):
        git(repo, "update-index", "--chmod=+x", path)
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "x")


MORE = "100644 blob " + "a" * 40 + "\tdocs/z.md\n"
# (name, the files that change after the green run, how the list or the call differs, docs_only)
SINCE_CASES = [
    ("the same files", {}, {}, "true"), ("a document", {"docs/a.md": "two\n"}, {}, "true"),
    ("a new and a deleted document", {"docs/c.md": "x\n", "docs/a.md": None}, {}, "true"),
    ("a document that a suite names", {"docs/named.md": "two\n"}, {}, "false"),
    ("go.md alone, and a suite names it", {"go.md": "two\n"}, {}, "false"),
    ("a document and code", {"docs/a.md": "two\n", "x.py": "x = 2\n"}, {}, "false"), ("code", {"x.py": "x = 2\n"}, {}, "false"),
    ("deleted code", {"x.py": None}, {}, "false"), ("a new suite", {"tests/Test-B.ps1": "1\n"}, {}, "false"),
    ("a document becomes a program", {"docs/a.md": "+x"}, {}, "false"),
    ("a name that git prints in quotes", {"docs/caf\u00e9.md": "x\n"}, {}, "false"),
    ("no list", {}, {"list": None}, "false"), ("the empty list of a red run", {}, {"list": lambda t: "red\n"}, "false"), ("an empty list", {}, {"list": lambda t: ""}, "false"),
    ("a list with only its first line", {}, {"list": lambda t: t.splitlines()[0] + "\n"}, "false"),
    ("a list with Windows line ends", {}, {"list": lambda t: t.replace("\n", "\r\n")}, "false"),
    ("a list of 25 hours ago", {}, {"list": lambda t: str(int(t[:10]) - 90000) + t[10:]}, "false"),
    ("a list from the future", {}, {"list": lambda t: str(int(t[:10]) + 9000) + t[10:]}, "false"),
    ("a list that lost a line of code", {}, {"list": lambda t: "\n".join(x for x in t.split("\n") if "x.py" not in x)}, "false"),
    ("a list with one more document", {}, {"list": lambda t: t + MORE}, "true"),
    ("other inputs of the workflow", {}, {"with_": "tests||y"}, "false"),
    ("the list of another pull request", {}, {"matched": "ps51-tested-71-100-1"}, "false"),
    ("the cache gave nothing", {}, {"matched": ""}, "false"),
]


def since_cases(tmp):
    """Test the step "Docs only?" of ps51 with the list of an earlier green run (docs_only.sh --list and --since).

    Args:
        tmp: a temporary folder.

    Returns:
        The count of failed cases.
    """
    fails, rules = 0, re.search(r'RULES: "(\w+)"', "\n".join(next(x for x in steps(PS51) if x.get("id") == "docs")["raw"])).group(1)

    def run(repo, matched="ps51-tested-7-100-1", with_="tests||x", **more):
        """Run the step in REPO. Returns its docs_only value and the folder with its own list."""
        temp = tempfile.mkdtemp(dir=tmp)
        env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", EVENT="pull_request", BASE_REF="main",
                   DEFAULT_BRANCH="main", ATTEMPT="1", BASE_SHA=git(repo, "rev-parse", "base"), HEAD_SHA=git(repo, "rev-parse", "HEAD"), RULES=rules,
                   GITHUB_OUTPUT=os.path.join(temp, "out"), RUNNER_TEMP=temp, MATCHED=matched, PREFIX="ps51-tested-7-", WITH=with_, **more)
        subprocess.run(["bash", "-c", step_block(PS51)], cwd=repo, check=True, capture_output=True, text=True, env=env)
        with open(os.path.join(temp, "out"), encoding="utf-8") as fh:
            return fh.read().split("\n")[0].removeprefix("docs_only="), temp

    for label, change, how, want in SINCE_CASES:
        repo, how = tempfile.mkdtemp(dir=tmp), dict(how)
        git(repo, "init", "-q", "-b", "main")
        commit_files(repo, {DETECTOR: REAL_DETECTOR, "x.py": "x = 0\n", "docs/a.md": "one\n", "docs/named.md": "one\n", "go.md": "one\n",
                      "tests/Test-A.ps1": "Get-Content docs/named.md, go.md\n"})
        git(repo, "tag", "base")
        commit_files(repo, {"x.py": "x = 1\n"})
        first, temp = run(repo, matched="")
        with open(os.path.join(temp, "ps51-tested.txt"), encoding="utf-8") as fh:
            tested = fh.read()
        change_list = how.pop("list", lambda t: t)
        commit_files(repo, change)
        if change_list:
            write(repo, "ps51-tested/list.txt", "")
            with open(os.path.join(repo, "ps51-tested/list.txt"), "w", encoding="utf-8", newline="") as fh:
                fh.write(change_list(tested))
        got, _ = run(repo, **how)
        ok = first == "false" and got == want and not os.path.exists(os.path.join(repo, "ps51-tested"))
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} ps51: the files that a green run tested: {label}: docs_only={got} (want {want})")
    # RULES stands for everything in the workflow that is no comment. So a changed workflow never takes a list of the old one.
    with open(os.path.join(ROOT, PS51), encoding="utf-8") as fh:
        text = "\n".join(ln for ln in fh.read().splitlines() if ln.strip() and not ln.strip().startswith("#") and " RULES: " not in ln)
    want = hashlib.sha256(text.encode()).hexdigest()[:12]
    fails += rules != want
    print(f"{'ok  ' if rules == want else 'FAIL'} ps51: RULES is the hash of the workflow; write RULES: \"{want}\"")
    return fails


OPEN = "## Round R07: x\nUpdated (build 1234abcd). [Paste](paste/App.txt)\n"
NONE = "## Round R07 passed\nYou have no test round to do now. Build 1234abcd.\n"
NIGHT = "x: Test-Path 'tests/parts.gitattributes'\n"
PART_LIST = ("src/** part=scan\nsrc/pdf* part=read\nsrc/pool.psm1 part=read,scan\ndocs/** part=none\npaste/** part=none\nrounds/** part=none\ngo.md part=none\n"
             "app/** part=app\n.github/** part=none\ntoolchain.json part=none\n/scripts/*.json part=none\nodd/** part=A;b\nset/** part\n")
# (name, files of the base that differ, files of the pull request, how the call differs, parts). A pull request always changes src/a.psm1 too.
PARTS_CASES = [
    ("one part", {}, {}, {}, "scan"),
    ("two parts", {}, {"app/a.js": "x"}, {}, "app scan"),
    ("a file of two parts", {}, {"src/pool.psm1": "x"}, {}, "read scan"),
    ("the last line of the list counts", {}, {"src/pdf.psm1": "x"}, {}, "read scan"), ("a file with no test", {}, {"docs/x.svg": "x"}, {}, "scan"),
    ("a changed and a new test file", {}, {"tests/A.Tests.ps1": "2", "tests/ps/Test-New.ps1": "1"}, {}, "scan tests/A.Tests.ps1 tests/ps/Test-New.ps1"),
    ("a deleted file", {}, {"src/pdf.psm1": None}, {}, "read scan"), ("a deleted test file", {}, {"tests/A.Tests.ps1": None}, {}, "full"),
    ("a file that is not in the list", {}, {"new.py": "x"}, {}, "full"), ("a helper of the tests", {}, {"tests/TestKit.ps1": "x"}, {}, "full"),
    ("a part that is no name", {}, {"odd/x": "x"}, {}, "full"), ("a line with no part", {}, {"set/x": "x"}, {}, "full"),
    ("a name with a space", {}, {"src/a b.psm1": "x"}, {}, "full"), ("a name that git prints in quotes", {}, {"src/caf\u00e9.psm1": "x"}, {}, "full"),
    ("the list changes", {}, {"tests/parts.gitattributes": PART_LIST + "# x\n"}, {}, "full"),
    ("a workflow, also with a line", {}, {".github/workflows/x.yml": "x"}, {}, "full"),
    ("the kit", {}, {".check.lock": "{}"}, {}, "full"), ("the tools, also with a line", {}, {"toolchain.json": "x"}, {}, "full"),
    ("the engine, also with a line", {}, {"scripts/anax.lock.json": "x"}, {}, "full"),
    ("no list on the base", {"tests/parts.gitattributes": None}, {}, {}, "full"),
    ("the pull request adds the list", {"tests/parts.gitattributes": None}, {"tests/parts.gitattributes": PART_LIST}, {}, "full"),
    ("a .gitattributes of the pull request", {}, {".gitattributes": "* part=none\n"}, {}, "full"),
    ("a .gitattributes of the base", {".gitattributes": "* part=none\n"}, {}, {}, "scan"),
    ("an older main-checks", {".github/workflows/main-checks.yml": "x\n"}, {}, {}, "full"),
    ("a new version, no round open", {}, {"go.md": NONE.replace("1234abcd", "9999abcd"), "paste/App.txt": "x"}, {}, "scan"),
    ("a round opens", {}, {"go.md": OPEN}, {}, "full"),
    ("a round opens, only the sentence goes", {}, {"go.md": NONE.replace("You have", "There is")}, {}, "full"),
    ("a hidden sentence does not close a round", {}, {"go.md": OPEN + "<!-- You have\nno test round --><!-- You have no test round -->\n"}, {}, "full"),
    ("an open round, its text changes", {"go.md": OPEN}, {"go.md": OPEN + "More text.\n"}, {}, "scan"),
    ("an open round, no page changes", {"go.md": OPEN}, {}, {}, "scan"),
    ("an open round, its build changes", {"go.md": OPEN}, {"go.md": OPEN.replace("1234abcd", "9999abcd")}, {}, "full"),
    ("an open round, its script changes", {"go.md": OPEN}, {"scripts/gov/paste/x.txt": "x"}, {}, "full"),
    ("an open round ends", {"go.md": OPEN}, {"go.md": NONE}, {}, "scan"),
    ("a script for a later round", {}, {"rounds/R08.txt": "x"}, {}, "scan"),
    ("a re-run", {}, {}, {"ATTEMPT": "2"}, "full"),
    ("a run by hand", {}, {}, {"EVENT": "workflow_dispatch"}, "full"),
    ("a pull request into another branch", {}, {}, {"BASE_REF": "feature"}, "full"), ("an older kit", {DETECTOR: "echo false\n"}, {}, {}, "full"),
    ("a kit that prints more", {DETECTOR: "echo 'parts: scan'; echo x\n"}, {}, {}, "full"),
]


def parts_cases(tmp):
    """Test which tests a pull request runs: the value parts of the step "Docs only?" (docs_only.sh --parts).

    Args:
        tmp: a temporary folder.

    Returns:
        The count of failed cases.
    """
    fails = 0
    for label, base, change, how, want in PARTS_CASES:
        repo, temp = tempfile.mkdtemp(dir=tmp), tempfile.mkdtemp(dir=tmp)
        git(repo, "init", "-q", "-b", "main")
        files = {DETECTOR: REAL_DETECTOR, "tests/parts.gitattributes": PART_LIST, ".github/workflows/main-checks.yml": NIGHT, "go.md": NONE, "src/a.psm1": "1",
                 "src/pdf.psm1": "1", "tests/A.Tests.ps1": "1", "tests/TestKit.ps1": "1"}
        commit_files(repo, {k: v for k, v in {**files, **base}.items() if v is not None})
        git(repo, "tag", "base")
        git(repo, "checkout", "-q", "-b", "work")
        commit_files(repo, {"src/a.psm1": "2", **change})
        env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
                   EVENT="pull_request", BASE_REF="main", DEFAULT_BRANCH="main", ATTEMPT="1",
                   BASE_SHA=git(repo, "rev-parse", "base"), HEAD_SHA=git(repo, "rev-parse", "HEAD"), RULES="", WITH="", MATCHED="", PREFIX="x",
                   GITHUB_OUTPUT=os.path.join(temp, "out"), RUNNER_TEMP=temp)
        env.update(how)
        done = subprocess.run(["bash", "-c", step_block(PS51)], cwd=repo, check=True, capture_output=True, text=True, env=env)
        with open(os.path.join(temp, "out"), encoding="utf-8") as fh:
            got = next((ln[6:] for ln in fh.read().splitlines() if ln.startswith("parts=")), "no value")
        fails += got != want
        print(f"{'ok  ' if got == want else 'FAIL'} ps51: the tests of a change: {label}: {got} (want {want})")
        if got != want:
            print(done.stderr)
    with open(os.path.join(ROOT, "scripts/round_ready.py"), encoding="utf-8") as fh:
        mark = re.search(r'^MARK = "(.+?)"', fh.read(), re.M).group(1)
    names = [x.get("name") for x in steps(PS51)]
    ok = names.count(mark + " ${{ steps.docs.outputs.tree }}") == 1
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} ps51: one step has the name that round_ready.py looks for: {mark}")
    return fails


def rerun_cases(url, tmp):
    """Test the step "A run after a time-out needs a cause" with the tries before it and the text of the pull request.

    Args:
        url: the address of the stand-in API.
        tmp: a temporary folder.

    Returns:
        The count of failed cases.
    """
    block, head, fails = next(x["run"] for x in steps(LOCAL) if x.get("name") == RERUN), "abcdef0" * 6, 0

    def tried(end, minutes):
        """The jobs of one try whose Repo checks ended END after MINUTES."""
        return {"jobs": [{"steps": [{"name": "Repo checks", "conclusion": end, "started_at": "2026-12-30T10:00:00Z",
                                     "completed_at": f"2026-12-30T10:{minutes:02d}:30Z"}]}]}
    cause = f"Text.\r\n- Timeout cause {head[:7]}: two checks ran beside each other in the VM\r\n"
    late, gone = tried("failure", 18), {"jobs": [{"steps": []}]}
    other = {"workflow_runs": [{"id": 7, "name": "local-checks", "run_attempt": 1}, {"id": 6, "name": "local-checks", "run_attempt": 2},
                               {"id": 5, "name": "check", "run_attempt": 1}]}
    for label, run, tries, body, want in [
            ("the first try", "7/1", {}, "", 0), ("a try that failed fast", "7/2", {"7/1": tried("failure", 9)}, "", 0),
            ("a time-out, no cause", "7/2", {"7/1": late}, "Text", 1), ("a time-out, a cause", "7/2", {"7/1": late}, cause, 0),
            ("a cause for another commit", "7/2", {"7/1": late}, cause.replace("abcdef0", "1234567"), 1),
            ("a cause of two words", "7/2", {"7/1": late}, f"Timeout cause {head[:7]}: was slow", 1),
            ("a time-out, a cancelled try, no cause", "7/3", {"7/1": late, "7/2": gone}, None, 1),
            ("GitHub ended the job at its limit", "7/2", {"7/1": tried("cancelled", 40)}, "", 1),
            ("a try that a person cancelled", "7/2", {"7/1": tried("cancelled", 3)}, "", 0),
            ("a slow try that passed", "7/2", {"7/1": tried("success", 19)}, "", 0), ("GitHub gives no answer", "7/2", {}, "", 0),
            ("a reopened pull request after a time-out", "7/1", {"6/2": late, "6/1": gone}, "", 1),
            ("an older run of this commit passed", "7/1", {"6/2": tried("success", 9), "6/1": late}, "", 0),
            ("only another workflow ran out of time", "7/1", {"6/2": gone, "6/1": gone, "5/1": late}, "", 0),
            ("a run by hand after a time-out", "7/1 hand", {"6/2": late}, "", 1),
            ("a run by hand, no open pull request", "7/1 hand", {"6/2": late}, "closed", 0)]:
        (num, attempt), hand = run.removesuffix(" hand").split("/"), run.endswith("hand")
        Api.answers = {f"actions/runs/{k.replace('/', '/attempts/')}/jobs": v for k, v in tries.items()} | {
            "pulls/5": {"body": body}, "actions/runs?per_page=100&head_sha=": other,
            f"commits/{head[:40]}/pulls": [{"state": "closed" if body == "closed" else "open", "body": body}]}
        out = os.path.join(tempfile.mkdtemp(dir=tmp), "out")
        got = subprocess.run(["bash", "-c", block], capture_output=True, text=True, check=False, env=api_env(
            url, ATTEMPT=attempt, RUN=num, PR="" if hand else "5", HEAD_SHA=head[:40], GITHUB_WORKFLOW="local-checks", GITHUB_OUTPUT=out))
        ok = got.returncode == want and os.path.exists(out) == bool(want) and ("Traceback" not in got.stderr)
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} reusable-local-checks.yml: a run after a time-out: {label}{'' if ok else got.stdout + got.stderr}")
    return fails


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
    # The blocks differ in three places. One is the SKIP line that names what each workflow leaves out. The others are the part for
    # the tests that passed before and the changed parts. Only ps51 has it: the local checks of a project read more files than its code.
    before = re.compile(r" *# Only documents changed since a green run.*?\n {4}fi\n", re.S)
    same = [[ln for ln in before.sub("", b).splitlines() if "SKIP: docs-only change" not in ln and "rm -rf ps51-tested" not in ln
             and "parts" not in ln and "tree=" not in ln] for b in blocks]
    if same[0] != same[1]:
        print("FAIL the two workflows hold different 'Docs only?' blocks")
        fails += 1
    fails += one_job_cases(LOCAL, LOCAL_ORDER, [PR_GUARD], PLANS, "the steps Playwright WebUI matrix and Bandit ")
    fails += one_job_cases(PS51, PS51_ORDER, [LAST, CACHE, KEEP[1]], PS51_PLANS, "the heavy steps of ps51 ")
    repo = next(x for x in steps(LOCAL) if x.get("name") == "Repo checks")
    ok = any("DRAFT_FAST: ${{ steps.docs.outputs.docs_only != 'true' && steps.draft.outputs.fast }}" in ln for ln in repo["raw"])
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} reusable-local-checks.yml: a docs-only change never uses the fast lane of a draft")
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
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Api)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as tmp:
        url = f"http://127.0.0.1:{server.server_port}"
        fails += since_cases(tmp) + parts_cases(tmp) + rerun_cases(url, tmp)
    server.shutdown()
    print("DOCS-ONLY SELF-TEST " + ("PASS" if not fails else "FAIL"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
