#!/usr/bin/env python3
"""Toolchain pins: every tool version or action commit written in a workflow, check.sh or a lock file equals toolchain.json.

toolchain.json is the one home of the fleet's tool versions (plan docs/plans/2026-12-17-ci-load.md K3; audit anax #462
row 15: ruff, bandit, gitleaks, PSScriptAnalyzer and Playwright pins were copied by hand into about 20 files each).
The kit syncs toolchain.json to every project; this check then fails a pin that drifted from it.
Rules (each finding starts with TC-PIN):
    Python tools   `<name>==<version>` for each python_tools name (ruff, bandit, pytest ...), and the one line of
                   tests/playwright.lock for "playwright".
    gitleaks       `GITLEAKS_VERSION: <version>` and `gitleaks/v8@v<version>`.
    PSSA           `PSScriptAnalyzer <version>`, `pssa-<version>`, and `$ver = '<version>'` in a workflow file.
    Actions        `uses: <action>@<40-hex sha>` for each github_actions name (github/codeql-action/<sub> counts as
                   github/codeql-action).
Files read: .github/workflows/*.yml, docs/templates/workflows/*.yml, scripts/check.sh, scripts/check_sh_test.sh,
scripts/check.local.sh, requirements*.txt, tests/playwright.lock (each when present).
Usage:
    python3 scripts/toolchain_check.py          check this repository
    python3 scripts/toolchain_check.py --test   self-test in temporary folders
Prevents: one tool at two versions in one repo, or a pin that a toolchain.json bump left behind
Network: none.
Writes: none.
Credentials: none.
Run: scripts/check.sh runs it in both lanes where toolchain.json exists, and its self-test.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile

GLOBS = (".github/workflows/*.yml", "docs/templates/workflows/*.yml", "scripts/check.sh", "scripts/check_sh_test.sh",
         "scripts/check.local.sh", "requirements*.txt")
VER = r"([0-9][0-9A-Za-z.]*[0-9A-Za-z])"
# Python tools the fleet pins: a pin of one of these is checked even when toolchain.json lacks the name (then a FAIL).
KNOWN_PY = ("ruff", "bandit", "shellcheck-py", "pytest", "pytest-xdist", "playwright")
GITLEAKS_RES = (re.compile(r"GITLEAKS_VERSION:\s*[\"']?" + VER), re.compile(r"gitleaks/v8@v" + VER))
PSSA_RES = (re.compile(r"PSScriptAnalyzer\s+" + VER), re.compile(r"pssa-([0-9]+\.[0-9]+\.[0-9]+)"))
PSSA_VER_RE = re.compile(r"\$ver\s*=\s*[\"']([0-9]+\.[0-9]+\.[0-9]+)[\"']")
# A fallback dict in a workflow, e.g. {"ruff": "0.17.6", "shellcheck-py": "0.9.0.6"} (check.yml, reusable-local-checks.yml).
PY_DICT_RE = re.compile(r"[\"']([A-Za-z0-9_-]+)[\"']\s*:\s*[\"']" + VER + r"[\"']")
USES_RE = re.compile(r"uses:\s*['\"]?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)(/[^@\s'\"]*)?@([0-9a-f]{40})\b")


def load(root: pathlib.Path) -> dict:
    """toolchain.json as {kind: {name: version}}; raises on a missing or malformed file."""
    data = json.loads((root / "toolchain.json").read_text(encoding="utf-8"))
    py = {k: str(v) for k, v in data.get("python_tools", {}).items()}
    gl = data.get("go_tools", {}).get("gitleaks", {}).get("version")
    pssa = data.get("powershell_tools", {}).get("PSScriptAnalyzer")
    acts = {k: v["sha"] for k, v in data.get("github_actions", {}).items() if isinstance(v, dict) and "sha" in v}
    return {"python": py, "gitleaks": gl, "pssa": pssa, "actions": acts}


def files(root: pathlib.Path) -> list[pathlib.Path]:
    out: set[pathlib.Path] = set()
    for g in GLOBS:
        out.update(p for p in root.glob(g) if p.is_file())
    return sorted(out)


def scan(root: pathlib.Path) -> tuple[list[str], int]:
    """Return (findings, count of pins checked)."""
    tc = load(root)
    names = sorted(set(tc["python"]) | set(KNOWN_PY), key=len, reverse=True)  # pytest-xdist before pytest
    py_re = re.compile(r"(?<![A-Za-z0-9_-])(" + "|".join(re.escape(n) for n in names) + r")==" + VER) if names else None
    found: list[str] = []
    n = 0

    def want(rel: str, line: int, tool: str, got: str, exp: str | None) -> None:
        nonlocal n
        n += 1
        if exp is None:
            found.append(f"TC-PIN {rel}:{line}: {tool} {got} is pinned here, but toolchain.json has no {tool}")
        elif got != exp:
            found.append(f"TC-PIN {rel}:{line}: {tool} {got}, toolchain.json says {exp}")

    for path in files(root):
        rel = path.relative_to(root).as_posix()
        is_wf = rel.endswith(".yml")
        for i, text in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if py_re:
                for m in py_re.finditer(text):
                    want(rel, i, m.group(1), m.group(2), tc["python"].get(m.group(1)))
            for r in GITLEAKS_RES:
                for m in r.finditer(text):
                    want(rel, i, "gitleaks", m.group(1), tc["gitleaks"])
            for r in PSSA_RES:
                for m in r.finditer(text):
                    want(rel, i, "PSScriptAnalyzer", m.group(1), tc["pssa"])
            if is_wf:
                for m in PY_DICT_RE.finditer(text):
                    if m.group(1) in names:
                        want(rel, i, m.group(1), m.group(2), tc["python"].get(m.group(1)))
                for m in PSSA_VER_RE.finditer(text):
                    want(rel, i, "PSScriptAnalyzer", m.group(1), tc["pssa"])
                for m in USES_RE.finditer(text):
                    action = m.group(1)
                    if action in tc["actions"]:
                        want(rel, i, action, m.group(3), tc["actions"][action])
    lock = root / "tests" / "playwright.lock"
    if lock.is_file():
        got = lock.read_text(encoding="utf-8").strip()
        want("tests/playwright.lock", 1, "playwright", got, tc["python"].get("playwright"))
    return found, n


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--test", action="store_true", help="run the self-test")
    ap.add_argument("root", nargs="?", default=".", help="repository root (default: .)")
    a = ap.parse_args(argv)
    if a.test:
        return self_test()
    root = pathlib.Path(a.root).resolve()
    try:
        found, n = scan(root)
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as e:
        print(f"FAIL  toolchain pins: cannot read toolchain.json: {e}")
        return 1
    for f in found:
        print(f"FAIL  {f}")
    if found:
        print(f"FAIL  toolchain pins: {len(found)} of {n} pins differ from toolchain.json")
        return 1
    print(f"toolchain pins: {n} pins equal toolchain.json")
    return 0


def self_test() -> int:
    tc = {"python_tools": {"ruff": "1.0.0", "pytest": "2.0.0", "pytest-xdist": "3.0.0", "playwright": "4.0.0"},
          "go_tools": {"gitleaks": {"version": "8.1.0"}}, "powershell_tools": {"PSScriptAnalyzer": "1.2.3"},
          "github_actions": {"actions/checkout": {"sha": "a" * 40}, "github/codeql-action": {"sha": "b" * 40}}}
    good_wf = ("steps:\n  - uses: actions/checkout@" + "a" * 40 + "  # v1\n  - uses: github/codeql-action/init@" + "b" * 40
               + "\n  - run: pip install ruff==1.0.0 pytest==2.0.0 pytest-xdist==3.0.0\n    env:\n      GITLEAKS_VERSION: 8.1.0\n"
               + "  - run: |\n      $ver = '1.2.3'\n      # pinned PSScriptAnalyzer 1.2.3\n")
    cases = [
        ("all equal", {}, 0, 8),
        ("ruff drift", {"scripts/check.sh": "pip install ruff==1.0.1\n"}, 1, None),
        ("pytest-xdist read as itself", {"scripts/check.sh": "pip install pytest-xdist==3.0.1\n"}, 1, None),
        ("gitleaks go pin", {"scripts/check.sh": "go install github.com/x/gitleaks/v8@v8.0.9\n"}, 1, None),
        ("pssa $ver", {".github/workflows/b.yml": "run: |\n  $ver = '1.2.4'\n"}, 1, None),
        ("pssa file name", {"scripts/check.local.sh": "cat scripts/pssa-1.2.2.sha256\n"}, 1, None),
        ("action sha", {".github/workflows/b.yml": "- uses: actions/checkout@" + "c" * 40 + "\n"}, 1, None),
        ("codeql sub-action sha", {".github/workflows/b.yml": "- uses: github/codeql-action/analyze@" + "c" * 40 + "\n"}, 1, None),
        ("playwright lock", {"tests/playwright.lock": "4.0.1\n"}, 1, None),
        ("tool not in toolchain", {"requirements.txt": "bandit==1.9.4 \\\n"}, 1, None),
        ("unknown action ignored", {".github/workflows/b.yml": "- uses: other/act@" + "c" * 40 + "\n"}, 0, None),
        ("pssa $ver double quotes", {".github/workflows/b.yml": 'run: |\n  $ver = "1.2.4"\n'}, 1, None),
        ("fallback dict in a workflow", {".github/workflows/b.yml": 'run: t = {"ruff": "0.9.0", "x": "1.0"}\n'}, 1, None),
        ("$ver outside a workflow ignored", {"scripts/check.sh": "$ver = '9.9.9'\n"}, 0, None),
    ]
    bad = 0
    for name, extra, want_rc, want_n in cases:
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / ".github/workflows").mkdir(parents=True)
            (root / "scripts").mkdir()
            (root / "tests").mkdir()
            (root / "toolchain.json").write_text(json.dumps(tc), encoding="utf-8")
            (root / ".github/workflows/a.yml").write_text(good_wf, encoding="utf-8")
            for rel, text in extra.items():
                (root / rel).write_text(text, encoding="utf-8")
            found, n = scan(root)
            rc = 1 if found else 0
            ok = rc == want_rc and (want_n is None or n == want_n)
            print(f"{'ok  ' if ok else 'FAIL'} {name}: rc={rc} pins={n} {found[:1]}")
            bad += not ok
    with tempfile.TemporaryDirectory() as d:  # a broken toolchain.json is a FAIL, never a pass
        (pathlib.Path(d) / "toolchain.json").write_text("{", encoding="utf-8")
        rc = main([d])
        print(f"{'ok  ' if rc == 1 else 'FAIL'} broken toolchain.json: rc={rc}")
        bad += rc != 1
    print("TOOLCHAIN SELF-TEST " + ("FAIL" if bad else "PASS"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
