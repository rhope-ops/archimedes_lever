#!/usr/bin/env python3
"""Antigravity PreToolUse fail-closed guard adapter wrapping check_content.py and worker_guard.py.

Reads an Antigravity PreToolUse JSON payload on stdin and always exits 0 with strict protojson on stdout:
    {"decision":"allow"}
    {"decision":"deny","reason":"..."}

Antigravity user and workspace PreToolUse hooks fail open on non-zero exit, invalid JSON, or timeout.
This adapter traps every exception and installs a 10s SIGALRM deadline that writes a strict deny JSON
payload directly to stdout and exits 0. It calls check_content._hook directly (never hook()'s os._exit(2)).

Usage:
    python3 scripts/agy_pretool_guard.py < hook_event.json

Prevents: personal data, secrets, DoD boundary leaks, forbidden git history rewrites, and sensitive-file reads
          escaping Antigravity tool calls when hooks would otherwise fail open or miss Antigravity tool schemas.
Network: none.
Writes: none (writes only the JSON decision to stdout).
Credentials: none (check_content reads the denylist silently and never prints entries).
"""
import contextlib
import io
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

TIMEOUT_DEFAULT_S = 10
READ_SEARCH_TOOLS = frozenset(("view_file", "view_file_outline", "view_code_item", "grep_search"))
READ_PATH_KEYS = ("AbsolutePath", "SearchPath", "TargetFile", "Path", "file_path", "path")
OAUTH_CLI_RE = re.compile(r"(?<![\w.-])(?:gmail|gdrive|gdocs|gsheets|gslides|gcalendar)(?![\w-])")
TIMEOUT_PAYLOAD = b'{"decision":"deny","reason":"agy_pretool_guard: timeout; fail closed"}\n'


def _timeout_seconds():
    """Return the SIGALRM timeout in seconds (1..10, default 10).

    Returns:
        Integer timeout in seconds.
    """
    raw = os.environ.get("AGY_GUARD_TIMEOUT_S", "")
    if raw.isdigit():
        val = int(raw)
        if 1 <= val <= TIMEOUT_DEFAULT_S:
            return val
    return TIMEOUT_DEFAULT_S


def _on_alarm(*_):
    """SIGALRM handler: emit strict deny protojson to fd 1 and exit 0 immediately."""
    os.write(1, TIMEOUT_PAYLOAD)
    os._exit(0)


def _emit(decision, reason=""):
    """Format a strict Antigravity PreToolUse protojson decision string.

    Args:
        decision: "allow" or "deny".
        reason: optional human-readable denial reason.

    Returns:
        Compact JSON string with only allowed protojson keys.
    """
    if decision == "allow":
        return '{"decision":"allow"}'
    clean = " ".join(str(reason).split())[:500] or "blocked by agy_pretool_guard"
    return json.dumps({"decision": "deny", "reason": clean}, separators=(",", ":"))


def _git_toplevel(where):
    """Return the git repository top-level directory for where, or None.

    Args:
        where: directory path string to inspect.

    Returns:
        Absolute repository root path string, or None outside a git repo.
    """
    if not where or not os.path.isdir(where):
        return None
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=where,
            capture_output=True,
            text=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else None


def _load_guard_modules(workspace_cwd, tool_cwd):
    """Locate and import check_content and worker_guard from sibling, repo, or kit checkout.

    Args:
        workspace_cwd: workspace root directory from the hook event.
        tool_cwd: working directory of the tool call.

    Returns:
        Tuple (check_content, worker_guard).

    Raises:
        ImportError: when the guard modules cannot be found.
    """
    candidates = [Path(__file__).resolve().parent]
    for base in (workspace_cwd, tool_cwd):
        top = _git_toplevel(base)
        if top:
            candidates.append(Path(top) / "scripts")
        if base and os.path.isdir(base):
            candidates.append(Path(base) / "scripts")
    candidates.append(Path.home() / "rhope-ops" / "archimedes_lever" / "scripts")

    for folder in candidates:
        if (folder / "check_content.py").is_file() and (folder / "worker_guard.py").is_file():
            folder_str = str(folder)
            if folder_str not in sys.path:
                sys.path.insert(0, folder_str)
            import check_content
            import worker_guard
            return check_content, worker_guard
    raise ImportError("check_content.py and worker_guard.py not found")


def _is_sensitive_name(name):
    """Return True if a filename or glob matches blocked secret-file patterns (case-insensitive).

    Args:
        name: file basename or glob segment.

    Returns:
        True when the name matches .env, .env.*, *.pem, *.key, id_rsa*, or id_ed25519*.
    """
    low = name.strip().lower()
    if not low:
        return False
    if low == ".env" or low.startswith(".env.") or low.startswith(".env*"):
        return True
    if low.endswith(".pem") or low.endswith(".key"):
        return True
    return low.startswith("id_rsa") or low.startswith("id_ed25519")


def _check_sensitive_read(args, tool_cwd):
    """Return a denial reason if a read/search tool targets a sensitive secret file, else None.

    Args:
        args: tool call arguments dict.
        tool_cwd: working directory for resolving relative paths.

    Returns:
        Denial reason string, or None when permitted.
    """
    paths = []
    for key in READ_PATH_KEYS:
        val = args.get(key)
        if isinstance(val, str) and val:
            paths.append(val)
    includes = args.get("Includes")
    if isinstance(includes, list):
        for pat in includes:
            if isinstance(pat, str):
                seg = os.path.basename(pat.rstrip("/\\")).strip("*?")
                if _is_sensitive_name(seg):
                    return f"blocked sensitive file pattern in Includes: {pat}"
    for raw in paths:
        lexical_base = os.path.basename(raw.rstrip("/\\"))
        if _is_sensitive_name(lexical_base):
            return f"blocked sensitive file read: {lexical_base}"
        expanded = os.path.expanduser(raw)
        joined = expanded if os.path.isabs(expanded) else os.path.join(tool_cwd, expanded)
        real_path = os.path.realpath(joined)
        real_base = os.path.basename(real_path.rstrip("/\\"))
        if _is_sensitive_name(real_base):
            return f"blocked sensitive file read (resolved symlink): {real_base}"
    return None


def _detect_branch(tool_cwd):
    """Return the active git branch in tool_cwd, including unborn HEAD via symbolic-ref.

    Args:
        tool_cwd: working directory where the command runs.

    Returns:
        Branch name string, or "" outside a git repository.
    """
    if not tool_cwd or not os.path.isdir(tool_cwd):
        return ""
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=tool_cwd,
            capture_output=True,
            text=True,
            timeout=3,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
        sym = subprocess.run(
            ["git", "symbolic-ref", "--short", "HEAD"],
            cwd=tool_cwd,
            capture_output=True,
            text=True,
            timeout=3,
        )
        if sym.returncode == 0 and sym.stdout.strip():
            return sym.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return ""


def _extra_git_reason(worker_guard, cmd, depth=0):
    """Block git diff --no-index/--output and git update-ref refs/tags/*, including in shell -c/eval.

    Args:
        worker_guard: imported worker_guard module.
        cmd: shell command string.
        depth: current recursion depth (capped at 3).

    Returns:
        Denial reason string, or None when permitted.
    """
    for seg in worker_guard.segments(cmd):
        for idx, word in enumerate(seg):
            inner = worker_guard._inner_command(seg, idx, word, depth)
            if inner is not None:
                why = _extra_git_reason(worker_guard, inner, depth + 1)
                if why:
                    return why
                break
            if word == "git" or word.endswith("/git"):
                why = _check_extra_git_args(worker_guard, seg[idx + 1:])
                if why:
                    return why
                break
    return None


def _check_extra_git_args(worker_guard, git_args):
    """Inspect words following git for diff --no-index/--output and update-ref refs/tags/*.

    Args:
        worker_guard: imported worker_guard module.
        git_args: list of argument strings after git.

    Returns:
        Denial reason string, or None when permitted.
    """
    i = 0
    while i < len(git_args) and git_args[i].startswith("-"):
        i += 2 if git_args[i] in worker_guard.GIT_OPTS_WITH_VALUE else 1
    if i >= len(git_args):
        return None
    sub, rest = git_args[i], git_args[i + 1:]
    if sub == "diff":
        for tok in rest:
            if tok == "--":
                break
            if tok in ("--no-index", "--output") or tok.startswith("--output="):
                return f"blocked git diff {tok} (AGENTS.md)"
    if sub == "update-ref":
        for tok in rest:
            if tok == "refs/tags" or tok.startswith("refs/tags/"):
                return 'blocked git update-ref on refs/tags/* (AGENTS.md "Git history")'
    return None


def _map_tool_to_check_content(tool_name, args):
    """Translate an Antigravity tool call into (tool_name, tool_input) for check_content._hook.

    Args:
        tool_name: Antigravity tool name.
        args: Antigravity tool arguments dict.

    Returns:
        Tuple (mapped_name, mapped_input).

    Raises:
        ValueError: when required write/edit fields have invalid types.
    """
    if tool_name == "write_to_file":
        target = args.get("TargetFile", "")
        content = args.get("CodeContent", "")
        if not isinstance(target, str) or not isinstance(content, str):
            raise ValueError("write_to_file requires string TargetFile and CodeContent")
        return "Write", {"file_path": target, "content": content}
    if tool_name == "replace_file_content":
        target = args.get("TargetFile", "")
        content = args.get("ReplacementContent", "")
        if not isinstance(target, str) or not isinstance(content, str):
            raise ValueError("replace_file_content requires string TargetFile and ReplacementContent")
        return "Edit", {"file_path": target, "old_string": args.get("TargetContent"), "new_string": content}
    if tool_name == "multi_replace_file_content":
        target = args.get("TargetFile", "")
        chunks = args.get("ReplacementChunks")
        if not isinstance(target, str) or not isinstance(chunks, list):
            raise ValueError("multi_replace_file_content requires string TargetFile and list ReplacementChunks")
        parts = []
        for chunk in chunks:
            if not isinstance(chunk, dict) or not isinstance(chunk.get("ReplacementContent", ""), str):
                raise ValueError("multi_replace_file_content chunk has invalid ReplacementContent")
            parts.append(chunk.get("ReplacementContent", ""))
        steps = [{"old_string": c.get("TargetContent"), "new_string": c.get("ReplacementContent", "")} for c in chunks]
        return "Edit", {"file_path": target, "new_string": "\n".join(parts), "edits": steps}
    if tool_name == "attach_project_resource" and args.get("type") == "user/file":
        mapped = dict(args)
        if isinstance(args.get("resource"), str):
            mapped["file_path"] = args["resource"]
        return tool_name, mapped
    return tool_name, args


def _run_check_content(check_content, mapped_name, mapped_input, workspace_cwd, tool_cwd):
    """Invoke check_content._hook with CLAUDE_PROJECT_DIR=workspace_cwd and cwd=tool_cwd.

    Args:
        check_content: imported check_content module.
        mapped_name: tool name for check_content._hook.
        mapped_input: tool_input dict for check_content._hook.
        workspace_cwd: workspace root (locks repo profile tier).
        tool_cwd: tool execution cwd (resolves relative paths).

    Returns:
        Tuple (exit_code, captured_stderr).
    """
    payload = json.dumps({"tool_name": mapped_name, "tool_input": mapped_input, "cwd": tool_cwd})
    prev_project = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = workspace_cwd
    out_buf, err_buf = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            rc = check_content._hook(payload)
    finally:
        if prev_project is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = prev_project
    return rc, err_buf.getvalue().strip()


def _resolve_cwds(event, args):
    """Split workspace_cwd (for CLAUDE_PROJECT_DIR) from tool_cwd (for git branch and relative paths).

    Args:
        event: parsed Antigravity hook event dict.
        args: tool call arguments dict.

    Returns:
        Tuple (workspace_cwd, tool_cwd).
    """
    ws_cwd = event.get("cwd")
    if not isinstance(ws_cwd, str) or not ws_cwd:
        ws_paths = event.get("workspacePaths")
        if isinstance(ws_paths, list) and ws_paths and isinstance(ws_paths[0], str) and ws_paths[0]:
            ws_cwd = ws_paths[0]
        else:
            ws_cwd = os.getcwd()
    raw_tool_cwd = args.get("Cwd") if isinstance(args.get("Cwd"), str) and args.get("Cwd") else args.get("cwd")
    tool_cwd = raw_tool_cwd if isinstance(raw_tool_cwd, str) and raw_tool_cwd else ws_cwd
    return ws_cwd, tool_cwd


def evaluate(stdin_text):
    """Evaluate one Antigravity PreToolUse hook payload and return (decision, reason).

    Args:
        stdin_text: raw JSON string received on stdin.

    Returns:
        Tuple ("allow", "") or ("deny", reason_str).
    """
    event = json.loads(stdin_text)
    if not isinstance(event, dict):
        return "deny", "invalid hook payload: expected JSON object"
    tool_call = event.get("toolCall")
    if not isinstance(tool_call, dict):
        return "deny", "invalid hook payload: missing toolCall object"
    tool_name = tool_call.get("name")
    args = tool_call.get("args", {})
    if not isinstance(tool_name, str) or not tool_name or not isinstance(args, dict):
        return "deny", "invalid hook payload: missing toolCall.name or args object"

    workspace_cwd, tool_cwd = _resolve_cwds(event, args)
    if tool_name in READ_SEARCH_TOOLS:
        why = _check_sensitive_read(args, tool_cwd)
        return ("deny", why) if why else ("allow", "")

    check_content, worker_guard = _load_guard_modules(workspace_cwd, tool_cwd)
    if tool_name == "run_command":
        cmd = args.get("CommandLine")
        if not isinstance(cmd, str):
            return "deny", "run_command missing string CommandLine"
        branch = _detect_branch(tool_cwd)
        why = worker_guard.reason(cmd, branch=branch) or _extra_git_reason(worker_guard, cmd)
        if why:
            return "deny", f"blocked by worker_guard: {why}"
        mapped_name = "run_command_oauth" if OAUTH_CLI_RE.search(cmd) else "Bash"
        rc, err = _run_check_content(check_content, mapped_name, {"command": cmd}, workspace_cwd, tool_cwd)
        return ("allow", "") if rc == 0 else ("deny", err or "blocked by check_content")

    mapped_name, mapped_input = _map_tool_to_check_content(tool_name, args)
    rc, err = _run_check_content(check_content, mapped_name, mapped_input, workspace_cwd, tool_cwd)
    return ("allow", "") if rc == 0 else ("deny", err or "blocked by check_content")


def main():
    """Run the Antigravity PreToolUse hook: always exit 0 with strict protojson on stdout.

    Returns:
        Always 0.
    """
    if hasattr(signal, "SIGALRM"):
        signal.signal(signal.SIGALRM, _on_alarm)
        signal.alarm(_timeout_seconds())
    try:
        raw = sys.stdin.read()
        decision, reason = evaluate(raw)
        sys.stdout.write(_emit(decision, reason) + "\n")
    except BaseException as exc:  # noqa: B036 - fail closed on every error
        sys.stdout.write(_emit("deny", f"agy_pretool_guard error ({exc.__class__.__name__}): {exc}") + "\n")
    finally:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
