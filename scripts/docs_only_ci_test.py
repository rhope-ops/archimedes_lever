#!/usr/bin/env python3
"""Self-test of the "Docs only?" step in the reusable ps51 and local-checks workflows.

Runs the step's bash block (taken from each workflow file; the blocks must match except for the SKIP line) in a small temporary git
repo for each case and reads the docs_only value it writes to GITHUB_OUTPUT.
Plan: docs/plans/2026-12-16-docs-only-ci.md. Network: none. Writes: temporary folders only. Credentials: none.
Prevents: a change to the step that skips the heavy CI steps for a pull request that changes code or rule files.
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOWS = [".github/workflows/reusable-ps51.yml", ".github/workflows/reusable-local-checks.yml"]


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
            elif key in ("name", "id", "if"):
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
        "Run tests in ConstrainedLanguage mode (clm_tests)",
        "Fail the job when the Anax cache step failed",
    },
    ".github/workflows/reusable-local-checks.yml": {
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


def run_case(block, tmp, files, event="pull_request", base=True, rename=None):
    """files: paths the PR adds; rename: (old, new) the PR renames. Returns the docs_only value."""
    repo = tempfile.mkdtemp(dir=tmp)
    git(repo, "init", "-q")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "base")
    if rename:
        with open(os.path.join(repo, rename[0]), "w", encoding="utf-8") as fh:
            fh.write("x = 1\n")
        git(repo, "add", "-A")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "base2")
    base_sha = git(repo, "rev-parse", "HEAD")
    for f in files:
        os.makedirs(os.path.dirname(os.path.join(repo, f)) or repo, exist_ok=True)
        with open(os.path.join(repo, f), "w", encoding="utf-8") as fh:
            fh.write("text\n")
    if rename:
        os.makedirs(os.path.dirname(os.path.join(repo, rename[1])), exist_ok=True)
        git(repo, "mv", rename[0], rename[1])
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "head")
    head_sha = git(repo, "rev-parse", "HEAD")
    out = os.path.join(repo, ".gh_output")
    env = dict(os.environ, EVENT=event, BASE_SHA=base_sha if base else "", HEAD_SHA=head_sha, GITHUB_OUTPUT=out,
               GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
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
]


def main():
    blocks = [step_block(p) for p in WORKFLOWS]
    fails = 0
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
    # check.sh's docs-only rule excludes the same folders as the workflow step (plan 2026-12-17, PR 1).
    with open(os.path.join(ROOT, "scripts/check.sh"), encoding="utf-8") as fh:
        sh = fh.read()
    want = "^docs/(brand|account-skills|templates|rules)/"
    ok = want in sh and all(want in b for b in blocks)
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} check.sh and both workflows exclude the same docs folders")
    with tempfile.TemporaryDirectory() as tmp:
        for path, block in zip(WORKFLOWS, blocks, strict=True):
            for name, files, kw, want in CASES:
                got = run_case(block, tmp, files, **kw)
                ok = got == want
                fails += not ok
                print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(path)}: {name}: docs_only={got} (want {want})")
    print("DOCS-ONLY SELF-TEST " + ("PASS" if not fails else "FAIL"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
