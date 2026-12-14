#!/usr/bin/env python3
"""Antigravity and Claude Code Stop hook: receipt gate.

Antigravity (default): blocks a turn from ending with untested code edits: if code files changed in the working tree
or in commits ahead of origin/main (or origin/master), it requires a clean tree with a matching passing
`.git/check-receipt` written by `scripts/check.sh`.
Anti-loop: always allows stop when `continuationActive` is true, when `terminationReason` is not `NO_TOOL_CALL`,
outside a git repo, or when no code files changed. Always exits 0 with strict protojson on stdout:
    {"decision":"allow"}
    {"decision":"continue","reason":"..."}

Claude Code (--claude, wired in .claude/settings.json "Stop"): blocks only when a code file of this branch (changed
since the merge base with origin/main, committed or not, untracked included; with no merge base: since the receipt
tree, else every code file) differs from the tree of the last passing receipt; with no receipt, any such code file
blocks; a git failure blocks. No code change since the last pass allows the stop with no check
run, so a turn that ends with a question or an error report ends at once. Anti-loop: allows when `stop_hook_active` is
true. Exit 0 always; a block prints {"decision":"block","reason":"..."}; an allow prints nothing.

Usage:
    python3 scripts/agy_stop_guard.py < stop_event.json
    python3 scripts/agy_stop_guard.py --claude < claude_stop_event.json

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


def _receipt_tree(repo):
    """Return the tree SHA of a passing .git/check-receipt ("<tree> <lane> PASS"), or None.

    Args:
        repo: repository root path string.

    Returns:
        Tree SHA string when the receipt exists, says PASS and names a tree in this repo; else None.
    """
    rc_dir, git_dir = _git(repo, "rev-parse", "--git-dir")
    if rc_dir != 0 or not git_dir:
        return None
    receipt = Path(git_dir if os.path.isabs(git_dir) else os.path.join(repo, git_dir)) / "check-receipt"
    if not receipt.is_file():
        return None
    parts = receipt.read_text(encoding="utf-8", errors="replace").strip().split()
    if len(parts) < 3 or parts[-1] != "PASS":
        return None
    rc, kind = _git(repo, "cat-file", "-t", parts[0])
    return parts[0] if rc == 0 and kind == "tree" else None


def _receipt_matches_head(repo):
    """Return True if .git/check-receipt records PASS for HEAD's exact tree SHA.

    Args:
        repo: repository root path string.

    Returns:
        True when receipt exists and matches HEAD^{tree} with PASS.
    """
    rc_tree, tree_sha = _git(repo, "rev-parse", "HEAD^{tree}")
    return rc_tree == 0 and bool(tree_sha) and _receipt_tree(repo) == tree_sha


def _branch_code_files(repo, base_ref, fallback):
    """Return the code files this branch changed: merge base with base_ref to the working tree.

    Args:
        repo: repository root path string.
        base_ref: default branch ref or None.
        fallback: tree-ish to use when there is no merge base (the receipt tree, else the empty tree).

    Returns:
        Set of repo-relative code paths (tracked changes and untracked files), or None when git fails (block).
    """
    base = fallback
    if base_ref:
        rc, mb = _git(repo, "merge-base", base_ref, "HEAD")
        if rc == 0 and mb:
            base = mb
    files = set()
    for args in (("diff", "--name-only", base, "--"), ("ls-files", "--others", "--exclude-standard")):
        rc, out = _git(repo, *args)
        if rc != 0:
            return None
        files.update(p for p in out.splitlines() if p and _is_code_file(p))
    return files


def _differs_from_tree(repo, tree, paths):
    """Return the paths whose working-tree content differs from tree (absent on one side counts).

    Args:
        repo: repository root path string.
        tree: tree SHA string.
        paths: iterable of repo-relative paths.

    Returns:
        Sorted list of differing paths.
    """
    paths = sorted(paths)
    if not paths:
        return []
    rc, out = _git(repo, "diff", "--name-only", tree, "--", *paths)
    changed = set(out.splitlines()) if rc == 0 else set(paths)
    for p in paths:  # git diff <tree> skips untracked files: compare their blob with the tree entry
        if p in changed:
            continue
        rc_t, tracked = _git(repo, "ls-files", "--", p)
        if rc_t == 0 and tracked:
            continue
        on_disk = os.path.isfile(os.path.join(repo, p))
        rc_r, old = _git(repo, "rev-parse", "--verify", "--quiet", f"{tree}:{p}")
        if not on_disk and rc_r != 0:
            continue  # deleted here and absent in the receipt tree: unchanged
        rc_w, blob = _git(repo, "hash-object", "--", p) if on_disk else (1, "")
        if rc_w != 0 or rc_r != 0 or blob != old:
            changed.add(p)
    return sorted(changed)


def evaluate_claude_stop(event, project_dir=""):
    """Evaluate one Claude Code Stop hook event.

    Args:
        event: parsed Stop hook JSON dict (fields used: stop_hook_active, cwd).
        project_dir: CLAUDE_PROJECT_DIR, used when the event has no cwd.

    Returns:
        None to allow the stop, or a dict {"decision":"block","reason":"..."}.
    """
    if not isinstance(event, dict) or event.get("stop_hook_active"):
        return None
    ws = event.get("cwd")
    if not isinstance(ws, str) or not ws:
        ws = project_dir or os.getcwd()
    repo = _repo_root(ws)
    if not repo or not (Path(repo) / "scripts" / "check.sh").is_file():
        return None
    tree = _receipt_tree(repo)
    rc_e, empty = _git(repo, "hash-object", "-t", "tree", "/dev/null")
    code = _branch_code_files(repo, _default_ref(repo), tree or (empty if rc_e == 0 else "HEAD"))
    if code is None:
        return {"decision": "block", "reason": "Stop guard: git could not list the changed files; run scripts/check.sh "
                "and git status, then report what failed."}
    if not code:
        return None
    changed = _differs_from_tree(repo, tree, code) if tree else sorted(code)
    if not changed:
        return None
    sample = ", ".join(changed[:5])
    msg = (f"Stop guard: {len(changed)} code file(s) changed since the last passing scripts/check.sh receipt "
           f"({sample}). Run scripts/check.sh and fix findings before you report done; if you stop to ask a question "
           "or report an error, say that the checks did not run.")
    return {"decision": "block", "reason": msg[:500]}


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
    """CLI entry: process an Antigravity (default) or Claude Code (--claude) Stop hook JSON payload on stdin.

    Returns:
        Exit code: 0 in Stop hook mode; 2 for any other argument (--check-stubs was removed).
    """
    claude = sys.argv[1:] == ["--claude"]
    if len(sys.argv) > 1 and not claude:
        print(f"agy_stop_guard: the only option is --claude (got {sys.argv[1]}); --check-stubs was removed",
              file=sys.stderr)
        return 2
    if claude:
        try:
            raw = sys.stdin.read()
            result = evaluate_claude_stop(json.loads(raw) if raw.strip() else {},
                                          os.environ.get("CLAUDE_PROJECT_DIR", ""))
        except Exception:
            result = None
        if result:
            sys.stdout.write(json.dumps(result, separators=(",", ":")) + "\n")
            sys.stdout.flush()
        return 0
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
