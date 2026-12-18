#!/usr/bin/env python3
"""Self-test of the "Docs only?" step in the reusable ps51 and local-checks workflows and of scripts/docs_only.sh.

Runs the step's bash block (taken from each workflow file; the blocks must match except for the SKIP line) in a small temporary git
repo for each case and reads the docs_only value it writes to GITHUB_OUTPUT. The base commit of a case holds this repo's
scripts/docs_only.sh (the one detector), so the cases test the detector as the step runs it: the copy of the PR base, never the PR's.
Plans: docs/plans/2026-12-16-docs-only-ci.md, docs/plans/2026-12-17-simple-fleet-checks.md (PR 3).
Network: none (a lock case fetches from a local kit repo: url.insteadOf). Writes: temporary folders only. Credentials: none.
Prevents: a change to the step or the detector that skips the heavy CI steps for a pull request that changes code or rule
files, or that lets a pull request choose its own detector.
"""
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOWS = [".github/workflows/reusable-ps51.yml", ".github/workflows/reusable-local-checks.yml"]
DETECTOR = "scripts/docs_only.sh"
with open(os.path.join(ROOT, DETECTOR), encoding="utf-8") as _fh:
    REAL_DETECTOR = _fh.read()


def steps(path):
    """The steps of a workflow file as dicts (name, id, if, run), read as text (no YAML module on the CI runner)."""
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    out, cur, run = [], None, None
    for ln in lines:
        if ln.startswith("      - ") or (ln and not ln.startswith("      ")):
            if run is not None:
                cur["run"] = "\n".join(run).rstrip("\n") + "\n"
            if not ln.startswith("      - "):
                cur, run = None, None
                continue
            cur = {}
            out.append(cur)
            run = None
            ln = "        " + ln[8:]
        if cur is None:
            continue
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


def step_block(path):
    for step in steps(path):
        if step.get("id") == "docs":
            return step["run"]
    raise AssertionError(f"{path}: no step with id: docs")


SKIPPED = {
    ".github/workflows/reusable-ps51.yml": {
        "Scan paste bundles with Windows Defender and PS 5.1 parser",
        "Parse PowerShell scripts and run pinned PSScriptAnalyzer 1.23.0",
        "Verify FIPS-banned *Managed classes throw (NIPR-FIPS)",
        "Fill the Anax engine cache",
        "Run PS 5.1 unit tests and WebBridge loopback HTTP contract tests",
        "Fail the job when the Anax cache step failed",
    },
    ".github/workflows/reusable-local-checks.yml": {
        "Playwright for the repo tests (only a repo with tests/playwright.lock)",
        "Playwright WebUI matrix and stress gate (only a repo that has the gate)",
        "Bandit (medium severity and higher)",
    },
}


def gated_steps(path):
    """Names of the steps whose if: reads the docs-only flag (only the plan's skip list may)."""
    return {s.get("name", "") for s in steps(path) if "steps.docs.outputs.docs_only" in s.get("if", "")}


def git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True, env=env).stdout.strip()


def write(repo, path, text):
    os.makedirs(os.path.dirname(os.path.join(repo, path)) or repo, exist_ok=True)
    with open(os.path.join(repo, path), "w", encoding="utf-8") as fh:
        fh.write(text)


def run_case(block, tmp, files, event="pull_request", base=True, rename=None, base_detector=REAL_DETECTOR,
             head_detector=None, lock=None, kit_detector=None):
    """files: paths the PR adds; rename: (old, new) the PR renames; base_detector: the base's scripts/docs_only.sh (None:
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
    ("a .md outside docs/", ["README.md"], {}, "false"),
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
    # A content finding does not skip the PS 5.1 steps (the Administrator, 2026-12-18), and the job still ends red on it.
    ps = steps(".github/workflows/reusable-ps51.yml")
    cc = [x for x in ps if x.get("id") == "content"]
    ok = len(cc) == 1 and cc[0].get("continue-on-error") == "true" and not cc[0].get("if")
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} reusable-ps51.yml: the content step (id: content) has continue-on-error: true and no if:")
    cache = [x for x in ps if x.get("id") == "anax_cache"]
    ok = len(cache) == 1 and "steps.content.outcome != 'failure'" in cache[0].get("if", "")
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} reusable-ps51.yml: the token step (anax_cache) does not run after a content finding")
    gate = ps[-1] if ps else {}
    ok = (gate.get("name") == "Fail the job when the content check failed"
          and gate.get("if") == "${{ !cancelled() && steps.content.outcome == 'failure' }}" and "exit 1" in gate.get("run", ""))
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} reusable-ps51.yml: the last step fails the job when the content check failed")
    # The blocks differ only in the SKIP line that names each workflow's skipped steps.
    same = [[ln for ln in b.splitlines() if "SKIP: docs-only change" not in ln] for b in blocks]
    if same[0] != same[1]:
        print("FAIL the two workflows hold different 'Docs only?' blocks")
        fails += 1
    for path in WORKFLOWS:
        got = gated_steps(path)
        ok = got == SKIPPED[path]
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: docs flag on exactly the skip list"
              + ("" if ok else f" (extra {sorted(got - SKIPPED[path])}, missing {sorted(SKIPPED[path] - got)})"))
    for path, block in zip(WORKFLOWS, blocks, strict=True):
        # The SKIP line names each gated step (its name up to " (" may be cut there), no more and no fewer.
        line = next((ln for ln in block.splitlines() if "SKIP: docs-only change:" in ln), "")
        named = line.split("SKIP: docs-only change:", 1)[-1].split('"', 1)[0].strip()
        parts = [x.strip() for x in named.split(";") if x.strip()]
        ok = len(parts) == len(SKIPPED[path]) and all(any(n.startswith(x) for n in SKIPPED[path]) for x in parts)
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: SKIP line names the skip list ({len(parts)} names)")
    # Draft fast lane (plan 2026-12-17-ci-load.md K5): the draft gate sits on exactly the docs-only skip list, so the
    # content check, gitleaks and the PR guard always run.
    for path in WORKFLOWS:
        fast = {x.get("name", "") for x in steps(path) if "steps.draft.outputs.fast != 'true'" in x.get("if", "")}
        ok = fast == SKIPPED[path]
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: draft gate on exactly the docs-only skip list"
              + ("" if ok else f" (extra {sorted(fast - SKIPPED[path])}, missing {sorted(SKIPPED[path] - fast)})"))
    # check.sh's docs-only rule is the detector's rule (plan 2026-12-17, PRs 1 and 3); the workflows hold no copy.
    with open(os.path.join(ROOT, "scripts/check.sh"), encoding="utf-8") as fh:
        sh = fh.read()
    rules = ["'^(docs/|\\.agents/rules/).*\\.md$'", "'^docs/(brand|account-skills|templates|rules)/'"]
    ok = all(r in sh and r in REAL_DETECTOR for r in rules) and not any(r in b for r in rules for b in blocks)
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} check.sh and scripts/docs_only.sh hold the same rule; the workflows hold no copy")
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
