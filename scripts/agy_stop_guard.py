#!/usr/bin/env python3
"""Antigravity Stop hook: receipt gate.

Blocks an Antigravity turn from ending with untested code edits: if code files changed in the working tree or in
commits ahead of origin/main (or origin/master), it requires a clean tree with a matching passing `.git/check-receipt` written by `scripts/check.sh`.

Anti-loop: always allows stop when `continuationActive` is true, when `terminationReason` is not `NO_TOOL_CALL`,
outside a git repo, or when no code files changed. Always exits 0 with strict protojson on stdout:
    {"decision":"allow"}
    {"decision":"continue","reason":"..."}

Usage:
    python3 scripts/agy_stop_guard.py < stop_event.json

Prevents: an agent claiming code work is done and tested when checks never ran on the current tree.
Network: none.
Writes: none.
Credentials: none.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

CODE_SUFFIXES = frozenset((
    ".py", ".ps1", ".psm1", ".psd1", ".sh", ".bash", ".js", ".mjs", ".cjs",
    ".ts", ".tsx", ".jsx", ".html", ".css", ".go", ".rs", ".java", ".cs",
))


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
    if dirty_code:
        reasons.append(f"{len(dirty_code)} uncommitted code file(s) with no passing scripts/check.sh receipt")
    elif committed_code and not _receipt_matches_head(repo):
        reasons.append("code commits ahead of main have no matching passing scripts/check.sh receipt for HEAD")

    if reasons:
        msg = "Stop guard: " + "; ".join(reasons) + ". Run scripts/check.sh and fix findings before reporting done."
        return {"decision": "continue", "reason": msg[:500]}
    return {"decision": "allow"}


def main():
    """CLI entry: process an Antigravity Stop hook JSON payload on stdin.

    Returns:
        Exit code: 0 in Stop hook mode; 2 when any argument is given (no options; --check-stubs was removed).
    """
    if len(sys.argv) > 1:
        print(f"agy_stop_guard: no options (got {sys.argv[1]}); --check-stubs was removed", file=sys.stderr)
        return 2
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
