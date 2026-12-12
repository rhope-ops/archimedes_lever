#!/usr/bin/env python3
"""Antigravity Stop hook and diff-scoped anti-stub check.

Blocks an Antigravity turn from ending with untested code edits or newly added stub/placeholder code:
1. Receipt gate: if code files changed in the working tree or in commits ahead of origin/main (or origin/master),
   requires a clean tree with a matching passing `.git/check-receipt` written by `scripts/check.sh`.
2. Diff-scoped anti-stub scan: flags TODO/FIXME/XXX/HACK comments, NotImplemented/NotImplementedError raises,
   and empty `def`/`function` stub bodies (`pass` / `...`) in added lines of non-test code files.

Anti-loop: always allows stop when `continuationActive` is true, when `terminationReason` is not `NO_TOOL_CALL`,
outside a git repo, or when no code files changed. Always exits 0 with strict protojson on stdout:
    {"decision":"allow"}
    {"decision":"continue","reason":"..."}

Usage:
    python3 scripts/agy_stop_guard.py < stop_event.json
    python3 scripts/agy_stop_guard.py --check-stubs [BASE_REF]

Prevents: an agent claiming code work is done and tested when checks never ran on the current tree or when
          newly added code still contains stubs or unimplemented placeholders.
Network: none.
Writes: none.
Credentials: none.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CODE_SUFFIXES = frozenset((
    ".py", ".ps1", ".psm1", ".psd1", ".sh", ".bash", ".js", ".mjs", ".cjs",
    ".ts", ".tsx", ".jsx", ".html", ".css", ".go", ".rs", ".java", ".cs",
))
TEST_PATH_RE = re.compile(r"(?:^|/)(?:tests?|__tests__|spec)/|(?:_test\.py|\.Tests\.ps1|\.test\.[jt]sx?|\.spec\.[jt]sx?)$")
STUB_TODO_RE = re.compile(r"(?:#|//)\s*(?:TODO|FIXME|XXX|HACK)\b", re.IGNORECASE)
STUB_NOTIMPL_RE = re.compile(
    r"\b(?:raise\s+NotImplementedError|NotImplementedError\s*\(|throw\s+['\"]Not\s+implemented|throw\s+\[(?:System\.)?NotImplementedException\])"
)
DEF_LINE_RE = re.compile(r"^\s*(?:async\s+)?def\s+\w+\s*\(")
EMPTY_BODY_RE = re.compile(r"^\s*(?:pass|\.\.\.)\s*(?:#.*)?$")


def _git(repo, *args, strip=True):
    """Run git in repo and return (returncode, stdout).

    Args:
        repo: repository path string.
        *args: git arguments.
        strip: if True, strip leading/trailing whitespace; if False, strip only trailing newlines.

    Returns:
        Tuple (returncode, stdout string).
    """
    try:
        res = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, timeout=5)
        out = res.stdout.strip() if strip else res.stdout.rstrip("\r\n")
        return res.returncode, out
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def _repo_root(where):
    """Return the git top-level directory for where, or None.

    Args:
        where: directory path string.

    Returns:
        Absolute repo root path string, or None.
    """
    if not where or not os.path.isdir(where):
        return None
    rc, out = _git(where, "rev-parse", "--show-toplevel")
    return out if rc == 0 and out else None


def _default_ref(repo):
    """Return origin/main or origin/master if present in repo, else None.

    Args:
        repo: repository root path string.

    Returns:
        Ref name string, or None.
    """
    for ref in ("origin/main", "origin/master"):
        rc, _ = _git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        if rc == 0:
            return ref
    return None


def _is_code_file(rel_path):
    """Return True if rel_path has a code file suffix.

    Args:
        rel_path: repo-relative path string.

    Returns:
        True when rel_path is a code file.
    """
    return Path(rel_path).suffix.lower() in CODE_SUFFIXES


def _is_test_file(rel_path):
    """Return True if rel_path is a test file or inside a tests/ folder.

    Args:
        rel_path: repo-relative path string.

    Returns:
        True when rel_path is a test file.
    """
    norm = rel_path.replace("\\", "/")
    base = os.path.basename(norm)
    return bool(TEST_PATH_RE.search(norm)) or base.startswith("test_")


def _changed_files(repo, base_ref):
    """Return (dirty_code_files, committed_code_files) in repo.

    Args:
        repo: repository root path string.
        base_ref: default branch ref or None.

    Returns:
        Tuple (list of dirty code paths, list of committed code paths ahead of base_ref).
    """
    dirty_code = []
    rc, status = _git(repo, "status", "--porcelain", "--untracked-files=all", strip=False)
    if rc == 0 and status:
        for line in status.splitlines():
            path = line[3:].strip().split(" -> ")[-1].strip('"')
            if _is_code_file(path):
                dirty_code.append(path)

    committed_code = []
    if base_ref:
        rc, names = _git(repo, "diff", "--name-only", f"{base_ref}...HEAD")
        if rc == 0 and names:
            committed_code = [p for p in names.splitlines() if p and _is_code_file(p)]
    return dirty_code, committed_code


def _receipt_matches_head(repo):
    """Return True if .git/check-receipt records PASS for HEAD's exact tree SHA.

    Args:
        repo: repository root path string.

    Returns:
        True when receipt exists and matches HEAD^{tree} with PASS.
    """
    rc_dir, git_dir = _git(repo, "rev-parse", "--git-dir")
    rc_tree, tree_sha = _git(repo, "rev-parse", "HEAD^{tree}")
    if rc_dir != 0 or rc_tree != 0 or not git_dir or not tree_sha:
        return False
    receipt = Path(git_dir if os.path.isabs(git_dir) else os.path.join(repo, git_dir)) / "check-receipt"
    if not receipt.is_file():
        return False
    parts = receipt.read_text(encoding="utf-8", errors="replace").strip().split()
    return len(parts) >= 3 and parts[0] == tree_sha and parts[-1] == "PASS"


def _scan_lines(rel_path, lines):
    """Scan (line_no, text) pairs of a non-test code file for stub patterns.

    Args:
        rel_path: repo-relative path string.
        lines: iterable of (line_no, text) tuples.

    Returns:
        List of finding strings ("path:line: kind").
    """
    findings, prev_def = [], False
    for line_no, text in lines:
        if STUB_TODO_RE.search(text):
            findings.append(f"{rel_path}:{line_no}: todo-stub")
        elif STUB_NOTIMPL_RE.search(text):
            findings.append(f"{rel_path}:{line_no}: not-implemented")
        elif prev_def and EMPTY_BODY_RE.match(text):
            findings.append(f"{rel_path}:{line_no}: empty-stub-body")
        prev_def = bool(DEF_LINE_RE.match(text))
    return findings


def _scan_diff_text(diff_text):
    """Scan unified diff text for stub/placeholder patterns in added lines of non-test code files.

    Args:
        diff_text: unified diff string from git diff.

    Returns:
        List of finding strings ("path:line: kind").
    """
    findings = []
    cur_file, line_no, prev_def = None, 0, False
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            cur_file = line[6:].strip()
            line_no, prev_def = 0, False
            continue
        if line.startswith("@@ "):
            m = re.search(r"\+(\d+)", line)
            line_no = int(m.group(1)) if m else 0
            prev_def = False
            continue
        if not cur_file or not _is_code_file(cur_file) or _is_test_file(cur_file):
            continue
        if line.startswith("+") and not line.startswith("+++"):
            text = line[1:]
            if STUB_TODO_RE.search(text):
                findings.append(f"{cur_file}:{line_no}: todo-stub")
            elif STUB_NOTIMPL_RE.search(text):
                findings.append(f"{cur_file}:{line_no}: not-implemented")
            elif prev_def and EMPTY_BODY_RE.match(text):
                findings.append(f"{cur_file}:{line_no}: empty-stub-body")
            prev_def = bool(DEF_LINE_RE.match(text))
            line_no += 1
        elif not line.startswith("-"):
            prev_def = False
            line_no += 1
    return findings


def scan_stubs(repo, base_ref=None):
    """Scan working tree diff from merge-base (or HEAD) plus untracked non-test code files for stubs.

    Args:
        repo: repository root path string.
        base_ref: optional git ref to diff against (defaults to origin/main or origin/master).

    Returns:
        List of finding strings ("path:line: kind").
    """
    ref = base_ref or _default_ref(repo)
    diff_target = "HEAD"
    if ref:
        rc_mb, mb = _git(repo, "merge-base", ref, "HEAD")
        if rc_mb == 0 and mb:
            diff_target = mb
    findings = []
    rc, diff_out = _git(repo, "diff", "-U0", "--no-color", diff_target, strip=False)
    if rc == 0 and diff_out:
        findings.extend(_scan_diff_text(diff_out))
    rc_u, untracked = _git(repo, "ls-files", "--others", "--exclude-standard")
    if rc_u == 0 and untracked:
        for rel in untracked.splitlines():
            if not rel or not _is_code_file(rel) or _is_test_file(rel):
                continue
            full = Path(repo) / rel
            if full.is_file():
                text = full.read_text(encoding="utf-8", errors="replace")
                findings.extend(_scan_lines(rel, enumerate(text.splitlines(), 1)))
    return sorted(set(findings))


def evaluate_stop(event):
    """Evaluate one Antigravity Stop hook event and return a strict protojson dict.

    Args:
        event: parsed Stop hook JSON dict.

    Returns:
        Dict {"decision":"allow"} or {"decision":"continue","reason":"..."}.
    """
    if not isinstance(event, dict):
        return {"decision": "allow"}
    if event.get("continuationActive"):
        return {"decision": "allow"}
    term = event.get("terminationReason", "NO_TOOL_CALL")
    if term and term != "NO_TOOL_CALL":
        return {"decision": "allow"}

    ws = event.get("cwd")
    if not isinstance(ws, str) or not ws:
        paths = event.get("workspacePaths")
        ws = paths[0] if isinstance(paths, list) and paths and isinstance(paths[0], str) else os.getcwd()
    repo = _repo_root(ws)
    if not repo or not (Path(repo) / "scripts" / "check.sh").is_file():
        return {"decision": "allow"}

    base_ref = _default_ref(repo)
    dirty_code, committed_code = _changed_files(repo, base_ref)
    if not dirty_code and not committed_code:
        return {"decision": "allow"}

    reasons = []
    stubs = scan_stubs(repo, base_ref)
    if stubs:
        sample = ", ".join(stubs[:5])
        reasons.append(f"stub/placeholder code found in diff ({len(stubs)}): {sample}")
    if dirty_code:
        reasons.append(f"{len(dirty_code)} uncommitted code file(s) with no passing scripts/check.sh receipt")
    elif committed_code and not _receipt_matches_head(repo):
        reasons.append("code commits ahead of main have no matching passing scripts/check.sh receipt for HEAD")

    if reasons:
        msg = "Stop guard: " + "; ".join(reasons) + ". Run scripts/check.sh and fix findings before reporting done."
        return {"decision": "continue", "reason": msg[:500]}
    return {"decision": "allow"}


def main():
    """CLI entry: run --check-stubs or process an Antigravity Stop hook JSON payload on stdin.

    Returns:
        Exit code (always 0 in Stop hook mode; 1 when --check-stubs finds stubs).
    """
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check-stubs", nargs="?", const="", metavar="BASE_REF",
                    help="scan diff against BASE_REF (default origin/main) for stub code")
    args = ap.parse_args()
    if args.check_stubs is not None:
        repo = _repo_root(os.getcwd())
        if not repo:
            print("STUB CHECK SKIP: not inside a git repository")
            return 0
        found = scan_stubs(repo, args.check_stubs or None)
        for item in found:
            print(f"STUB: {item}")
        print(f"STUB CHECK {'FAIL' if found else 'PASS'}: {len(found)} finding(s)")
        return 1 if found else 0

    try:
        raw = sys.stdin.read()
        event = json.loads(raw) if raw.strip() else {}
        result = evaluate_stop(event)
    except Exception:
        result = {"decision": "allow"}
    sys.stdout.write(json.dumps(result, separators=(",", ":")) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
