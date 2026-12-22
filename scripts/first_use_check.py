#!/usr/bin/env python3
"""Session-start check: is this repo set up, and can the personal-data guard check names here?

Prevents: work that starts in a repo that still has template placeholders, or with no name denylist (so every push is blocked), and
a resumed session that starts a new plan review.

Usage:
    python3 scripts/first_use_check.py         # prints what the agent must do first; prints nothing when all is set
    python3 scripts/first_use_check.py --test  # self-test; prints FIRST USE TEST PASS

Claude Code and Antigravity run it as a SessionStart hook (.claude/settings.json, .agents/hooks.json); its output goes into
the session's context.
Other agents run it at the start of a session (AGENTS.md "Start of session").

It reports:
    FIRST USE       the repo still has template placeholders (a new project made from the template, not set up):
                    replace them by hand before any other work.
    KIT             the repo is the kit itself (origin named archimedes_lever): work here is work on the kit;
                    the kit does not set up new projects (the Administrator, 2026-12-04).
    DENYLIST        the repo has the settings file .check but this session has no name denylist, so pushes will be blocked.
    RESUMED         the hook input says source "resume" or "compact" (a restart or a compaction, not a new session):
                    this line (plus DENYLIST when it applies) instead of KIT and FIRST USE: the agent runs the check-in and
                    continues the approved plan, without a new plan review (the Administrator, 2026-11-18).
The kit repo itself keeps its placeholders on purpose: it gets the KIT line, never FIRST USE.
Exit 0 always: a session-start hook informs, it never blocks. Standard library only.
Network: none.
Writes: none (the self-test: a temporary repo).
Credentials: none; it reads whether a name denylist exists (an environment variable or a file), never its words.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

TEMPLATE_NAME = "archimedes_lever"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_blocks import PLACEHOLDER  # noqa: E402 - the one placeholder pattern (scripts/check_blocks.py)


def origin_name(root):
    """The repo name of the origin remote, lower case ("" when there is no origin)."""
    r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=root, capture_output=True, text=True)
    url = r.stdout.strip() if r.returncode == 0 else ""
    return re.sub(r"\.git$", "", url.rstrip("/")).rsplit("/", 1)[-1].lower()


def has_denylist():
    """Same rule as check_content.py (shared helper): the first source with at least one entry."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import check_content
    return check_content.denylist_source()[1] is not None


def messages(root):
    """The session-start lines this repo needs: KIT, FIRST USE and DENYLIST, plus a note for a check that failed.

    Args:
        root: the repo root (a path).

    Returns:
        A list of lines to print.
    """
    root = pathlib.Path(root)
    out = []
    try:
        agents = root / "AGENTS.md"
        text = agents.read_text(errors="replace") if agents.is_file() else ""
        is_kit = origin_name(root) == TEMPLATE_NAME
        first_use = PLACEHOLDER.search(text) and not is_kit
    except Exception as e:  # each check on its own: one failure must not hide the other
        first_use, is_kit, text = False, False, ""
        out.append(f"first_use_check: placeholder check skipped ({e})")
    if is_kit:
        out.append("KIT: this is archimedes_lever, the Administrator's fleet repo (not a starter kit or a template). "
                   "A request here is work on the kit; it does not set up a new project.")
    if first_use:
        out.append("FIRST USE: this repo still has template placeholders. Before any other work, "
                   "replace each {{...}} value in AGENTS.md and docs/ by hand (ask the Administrator for each value).")
    try:
        guard_on = (root / ".check").is_file() or (root / ".pii-guard").is_file()
        guard_without_list = guard_on and not has_denylist()
    except Exception as e:
        guard_without_list = False
        out.append(f"first_use_check: denylist check skipped ({e})")
    if guard_without_list:
        in_ag = os.path.isdir(os.environ.get("AG_VM_MARKER", "/opt/antigravity"))
        try:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import check_content
            warn = check_content.warn_mode(root)
        except Exception:
            warn = False
        if in_ag:
            out.append("DENYLIST: this Antigravity VM has no name denylist, so pushes will be blocked. Copy the agents' "
                       "name-list file from the Administrator's Google Drive to ~/.config/pii-guard/denylist.txt without "
                       "printing it (.agents/rules/security-and-pii.md), then push again. Never ask for the names in chat.")
        else:
            effect = ("names are not checked (starter tier: pushes only warn)" if warn else "pushes will be blocked")
            out.append("DENYLIST: this repo has the personal-data guard on, but this session has no name denylist, so "
                       + effect + ". Ask the Administrator to add the environment variable PII_GUARD_DENYLIST to this "
                       "cloud environment (environment menu in the session title bar > Edit > Environment variables; "
                       "names comma separated; a new session picks it up), or, on their own computer, the file "
                       "~/.config/pii-guard/denylist.txt. Never ask for the names in chat. Details: docs/FIRST_USE.md.")
    return out


RESUMED = ("RESUMED: this session restarted or its context was compacted; it is not a new session. Run "
           "scripts/session_checkin.sh for the git state, then continue the approved plan in docs/NEXT_PROMPT.md (in the kit: "
           "docs/KIT_HANDOFF.md; or the plan in the summary above) from the first step that is not done. Do not review the "
           "plan again and do not ask questions the Administrator already answered; code reviews and checks still apply.")


def hook_source(raw):
    """The "source" field of the SessionStart hook input ("" when the input is empty or not JSON)."""
    try:
        data = json.loads(raw or "{}")
        return data.get("source", "") if isinstance(data, dict) else ""
    except ValueError:
        return ""


def read_pipe_threaded(fd):
    """Read a pipe where select does not work (Windows): a reader thread, the same limits as read_hook_input.

    Args:
        fd: the file descriptor of stdin.

    Returns:
        The input as text, or "" when nothing arrives within 2 s.
    """
    import threading
    import time
    chunks, state = [], {"size": 0}

    def pump():
        """Read chunks until EOF or 1 MB."""
        while state["size"] < 1_000_000:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
            state["size"] += len(chunk)

    start = time.monotonic()
    reader = threading.Thread(target=pump, daemon=True)
    reader.start()
    reader.join(2.0)
    if chunks and reader.is_alive():
        reader.join(max(0.0, 5.0 - (time.monotonic() - start)))
    return b"".join(list(chunks)).decode("utf-8", "replace")


def read_hook_input():
    """The hook input on stdin; "" for a terminal or when nothing arrives within 2 s. Stops at 1 MB or 5 s (never hangs).

    Returns:
        The input as text, or "".
    """
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return ""
        if os.name == "nt":  # select works on sockets only there
            return read_pipe_threaded(sys.stdin.fileno())
        import select
        import time
        fd, chunks, wait, size, end = sys.stdin.fileno(), [], 2.0, 0, time.monotonic() + 5
        # read only what arrives: never wait for an EOF that may not come
        while size < 1_000_000 and time.monotonic() < end and select.select([fd], [], [], wait)[0]:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            wait = 0.2
        return b"".join(chunks).decode("utf-8", "replace")
    except Exception:  # no usable stdin: treat as a new session
        return ""


def hook_cases(d, expect):
    """Hook-input cases in repo d: the source field, and the real hook on resume, invalid UTF-8 and 3 MB of input.

    Args:
        d: a temporary git repo.
        expect: checks one case (label, got, want).
    """
    for raw, want in (('{"source": "resume"}', "resume"), ('{"source": "compact"}', "compact"),
                      ('{"source": "startup"}', "startup"), ("", ""), ("not json", ""), ("[1]", "")):
        expect(f"hook source of {raw!r}", hook_source(raw), want)
    os.environ["PII_GUARD_DENYLIST"] = "Sam"

    def run_hook(data):
        """Run the hook script on data."""
        return subprocess.run([sys.executable, os.path.abspath(__file__)], cwd=d, input=data,
                              capture_output=True, timeout=20)

    def hook(data):
        """Return the stdout of the hook run."""
        return run_hook(data).stdout

    expect("hook run with source resume: RESUMED only", [line.split(b":")[0] for line in
           hook(b'{"source": "resume"}').splitlines()], [b"RESUMED"])
    expect("hook run with invalid UTF-8: a new session", hook(b"\xff\xfe").startswith(b"RESUMED"), False)
    expect("hook run with 3 MB of input: ends, exit 0", run_hook(b"x" * 3_000_000).returncode, 0)


def ag_cases(d, expect):
    """Check Antigravity VM denylist messages across missing check.yml, private repo, and public repo states.

    Args:
        d: a temporary git repo path.
        expect: checks one case (label, got, want).
    """
    def kinds():
        """Return the message kinds for d."""
        return [m.split(":")[0] for m in messages(d)]

    ag_dir, ag_bin = pathlib.Path(d, "mock-ag"), pathlib.Path(d, "mock-bin")
    ag_dir.mkdir()
    ag_bin.mkdir()
    mock_gh = ag_bin / "gh"
    mock_gh.write_text("#!/bin/sh\nprintf '%s\\n' \"${MOCK_GH_PRIV:-true}\"\n")
    mock_gh.chmod(0o755)
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{ag_bin}:{old_path}"
    os.environ["AG_VM_MARKER"] = str(ag_dir)
    os.environ["MOCK_GH_PRIV"] = "true"
    expect("AG VM, no name list: DENYLIST even with .check denylist: warn (no host exception)", kinds(), ["DENYLIST"])
    pathlib.Path(d, ".check").write_text("profile: dod\n")
    os.environ["MOCK_GH_PRIV"] = "false"
    expect("AG VM without check.yml still prints DENYLIST", kinds(), ["DENYLIST"])
    wf = pathlib.Path(d, ".github", "workflows")
    wf.mkdir(parents=True)
    (wf / "check.yml").write_text("run: python3 scripts/check_content.py --require-denylist\n")
    os.environ["MOCK_GH_PRIV"] = "true"
    expect("AG VM on strict private repo keeps AG DENYLIST notice", kinds(), ["DENYLIST"])
    expect("AG VM guidance names the agents' Drive copy, not the cloud environment menu",
           any("~/.config/pii-guard/denylist.txt" in m and "environment menu" not in m for m in messages(d)), True)
    os.environ["MOCK_GH_PRIV"] = "false"
    expect("AG VM on public repo with check.yml still prints DENYLIST (no host exception)", kinds(), ["DENYLIST"])
    os.environ["PATH"] = old_path
    os.environ.pop("MOCK_GH_PRIV", None)
    os.environ["AG_VM_MARKER"] = os.devnull + ".no-ag"


def project_cases(d, expect):
    """Check the messages on a temporary repo through project setup and guard states.

    Args:
        d: a temporary directory path.
        expect: checks one case (label, got, want).
    """
    def run(*a):
        """Run a git command in d."""
        return subprocess.run(["git", *a], cwd=d, check=True, capture_output=True)

    run("init", "-q", "-b", "main")
    agents = pathlib.Path(d, "AGENTS.md")
    agents.write_text("# {{PROJECT_NAME}}: agent instructions\n")
    run("remote", "add", "origin", "https://github.com/someone/new-project.git")

    def kinds():
        """Return the message kinds for d."""
        return [m.split(":")[0] for m in messages(d)]

    expect("new project with placeholders", kinds(), ["FIRST USE"])
    run("remote", "set-url", "origin", "https://github.com/someone/Archimedes_Lever.git")
    expect("kit clone: KIT, not FIRST USE", kinds(), ["KIT"])
    good = any(m.startswith("KIT") and "does not set up a new project" in m for m in messages(d))
    print(("ok   " if good else "FAIL ") + "KIT: the kit says it is the fleet repo and sets up no new project")
    pathlib.Path(d, ".check").write_text("# on\n")
    expect("guard on, no denylist", kinds(), ["KIT", "DENYLIST"])
    os.environ["PII_GUARD_DENYLIST"] = "Sam"
    expect("guard on, denylist in environment", kinds(), ["KIT"])
    run("remote", "rename", "origin", "kit")
    expect("kit clone after 'git remote rename origin kit': FIRST USE", kinds(), ["FIRST USE"])
    run("remote", "add", "origin", "https://github.com/someone/Archimedes_Lever.git")
    os.environ.pop("PII_GUARD_DENYLIST")
    agents.write_text("# Demo: agent instructions\n")
    run("remote", "set-url", "origin", "https://github.com/someone/demo")
    expect("set-up project, guard on, no denylist", kinds(), ["DENYLIST"])
    pathlib.Path(d, ".check").write_text("denylist: warn\n")
    good = any("pushes only warn" in m for m in messages(d))
    print(("ok   " if good else "FAIL ") + "starter warn mode: DENYLIST says pushes only warn")
    ag_cases(d, expect)
    pathlib.Path(d, ".check").unlink()
    expect("set-up project, guard off", kinds(), [])
    hook_cases(d, expect)


def self_test():
    """Check the messages on a temporary repo through each state (new, kit clone, guard with and without denylist).

    Returns:
        The exit code: 0 pass, 1 fail.
    """
    # a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)
    ok = True

    def expect(name, got, want):
        """Print ok or FAIL for one case and remember a failure."""
        nonlocal ok
        good = got == want
        print(("ok   " if good else "FAIL ") + f"{name}: {got}")
        ok = ok and good

    saved = {k: os.environ.pop(k, None) for k in ("PII_GUARD_DENYLIST", "PII_GUARD_DENYLIST_FILE", "AG_VM_MARKER", "PATH")}
    if saved["PATH"] is not None:
        os.environ["PATH"] = saved["PATH"]
    os.environ["PII_GUARD_DENYLIST_FILE"] = os.devnull + ".missing"
    os.environ["AG_VM_MARKER"] = os.devnull + ".no-ag"
    try:
        with tempfile.TemporaryDirectory() as d:
            project_cases(d, expect)
    finally:
        for k, v in saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
    print("FIRST USE TEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def root():
    """The repo root (git), else CLAUDE_PROJECT_DIR, else the current directory."""
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else os.environ.get("CLAUDE_PROJECT_DIR", ".")


def main():
    """Print the messages for the current repo, or run --test; return the exit code.

    Returns:
        The exit code 0, or the exit code of the self-test.
    """
    if "--test" in sys.argv[1:]:
        return self_test()
    if hook_source(read_hook_input()) in ("resume", "compact"):
        print(RESUMED)
        for m in messages(root()):  # a resumed shell can lack the denylist: keep that warning
            if m.startswith("DENYLIST"):
                print(m)
        return 0
    for m in messages(root()):
        print(m)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # a session-start hook must never break the session
        print(f"first_use_check: skipped ({e})")
        sys.exit(0)
