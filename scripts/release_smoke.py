#!/usr/bin/env python3
"""Pre-release smoke run: a fresh clone of a project synced in cached mode must work for Antigravity (AG) and check.sh.

Prevents: a kit release tagged while AG setup is broken in a cached-mode project (a hook or rule names a kit script that a
fresh clone does not have, a hook that fails open or does not block, skills that ag_setup.sh does not copy), or while
scripts/check.sh fails in a fresh clone (on Windows, for example a race between its parallel steps).

What it does, in a temporary folder (the Administrator, 2026-12-14: "add the pre-release AG and Windows smoke run"):
  1. Makes a small invented project (FIXTURE_README), syncs the kit tree into it with scripts/sync_baseline.py --mode cached,
     points its .check.lock kit_url at the kit folder (so the install takes that tree, with no network) and commits.
  2. Clones it (the fresh clone that a person or AG gets). Before and after the kit install (scripts/check.sh --kit-install,
     as README.md names it), checks that each path that .agents/hooks.json, .agents/rules/*.md and scripts/ag_setup.sh
     name exists. A hook path missing before the install is a FAIL (AG runs the hooks at session start, before any install);
     a rule or ag_setup.sh path missing before the install is listed as "needs install", and is a FAIL after it.
  3. Runs each .agents/hooks.json command as written, through bash, in .agents (as AG runs it: SessionStart starts with
     "cd .."), before and after the install: SessionStart exits 0; PreToolUse allows a benign read and blocks a write of
     invented personal data (a deny from the guard itself, not from an error); Stop allows on a clean tree and asks to
     continue when an untested code file is present. Each hook must exit 0 (AG fails open on any other exit).
  4. Runs scripts/ag_setup.sh and checks that .agents/skills holds each kit skill file that the lock lists.
  5. With --check-runs N: runs scripts/check.sh (the full lane) N times in the fresh clone.
Output: one "FAIL <problem>" line per problem, NOTE and TIME lines, then "RELEASE SMOKE PASS" (exit 0) or
"RELEASE SMOKE FAIL: <n> problem(s)" (exit 1).

Usage:
    python3 scripts/release_smoke.py [--kit DIR] [--check-runs N] [--keep]
    python3 scripts/release_smoke.py --test      # self-test of the parsers and checks (no sync, no clone); SMOKE TEST PASS
Needs: git, bash (Git Bash on Windows), python3 on PATH, pip. The kit folder must have no uncommitted change to a tracked
file: the install takes its HEAD commit, the sync takes its files.
Network: none for the smoke itself (pip installs from the kit folder); scripts/ag_setup.sh may pip-install (PyPI) or
  go-install (Go proxy) a check tool that is missing, as it does in an AG session.
Writes: a temporary folder (removed at the end; --keep leaves it and prints its path); ag_setup.sh may install a missing
  check tool.
Credentials: none. The personal-data guard reads a temporary invented denylist, never the person's own list.
"""
import argparse
import contextlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
# The invented project. Its values are made up and obviously fake (AGENTS.md: invented data only).
FIXTURE_README = "# Smoke Fixture\n\nAn invented project that the kit's pre-release smoke run syncs and clones.\n"
FIXTURE_ARGS = ["--name", "Smoke Fixture", "--repo", "example-org/smoke-fixture", "--purpose",
                "An invented project for the kit release smoke run", "--timezone", "UTC", "--owner", "the administrator"]
GIT_ID = ["-c", "user.name=Smoke Fixture", "-c", "user.email=smoke@example.invalid", "-c", "commit.gpgsign=false"]
# Personal data the guard must block: an SSN shape (scripts/check_content_scan.py SSN), split so this file holds none.
PII_TEXT = "Invented record for the smoke run: Quill Zorbax, SSN 123-45-" + "6789\n"
DENYLIST_WORD = "Zorbaxquillinvented"  # an invented name for the temporary denylist (the guard never reads a real one)
PATH_TOKEN = re.compile(r"^(?:\.\./)*[\w.-]+(?:/[\w.-]+)+\.(?:py|sh)$")  # a script path in a hook command
RULE_PATH = re.compile(r"(?<![\w<>/.~-])((?:scripts|docs|\.claude|\.agents)/[\w./-]*\w)")  # not <kit>/scripts/...
AG_RUN = re.compile(r"\b(?:python3|bash|sh)\s+(scripts/[\w./-]*\w)")  # a script ag_setup.sh runs
# The 2 SessionStart calls that run only when their script exists ("[ ! -f P ] ||": bash skips them and goes on, so the hook
# does not fail open). The scan leaves out each one only when it is in the SessionStart command exactly as written here,
# right after "; ". Any other text, place or hook still counts (fail closed); a change to the hook needs a change here.
OPTIONAL_CALLS = (
    "[ ! -f scripts/first_use_check.py ] || printf '%s' \"$in\" | python3 scripts/first_use_check.py;",
    "[ ! -f scripts/ag_setup.sh ] || bash scripts/ag_setup.sh --skills-only 2>&1 | grep 'WARN';",
)
GUARD_ERRORS = ("agy_pretool_guard error", "agy_pretool_guard: timeout", "invalid hook payload")
# A deny of the PII write must come from scripts/check_content.py, whose block text names "personal data".
CHECK_TIMEOUT_S = 900  # one check.sh run; the CI job has its own limit (release.yml "smoke")
STEP_TIMEOUT_S = 600   # sync, clone, kit install, ag_setup.sh (ag_setup may pip-install or go-install a tool)


# The watcher of one command (not on Windows). It waits until its stdin closes or the time is over. Then it ends the command's
# whole process group. Its stdin closes when run() is done, and also when this script itself is killed.
WATCH = "import os, select, signal, sys; select.select([0], [], [], float(sys.argv[2])); os.killpg(int(sys.argv[1]), signal.SIGKILL)"


def end_tree(p):
    """End a command and every process that it started.

    Args:
        p: the Popen object; not on Windows it leads its own process group.
    """
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, check=False)
    else:
        with contextlib.suppress(OSError):
            os.killpg(p.pid, signal.SIGKILL)
    p.kill()


def run(cmd, cwd, env, timeout=STEP_TIMEOUT_S, stdin_text=None):
    """Run a command and capture its output; a timeout or a missing program is an exit code, never an exception.

    The command leaves no process behind: its whole process group ends with it, at the timeout, and when this script is killed.

    Args:
        cmd: the argument list.
        cwd: the working folder.
        env: the environment.
        timeout: seconds before the command is stopped.
        stdin_text: text for stdin, or None for no input.

    Returns:
        (exit code, stdout, stderr); 124 on a timeout, 127 when the program is missing.
    """
    posix, watch, pipe = os.name != "nt", None, subprocess.PIPE
    try:
        p = subprocess.Popen(cmd, cwd=str(cwd), env=env, stdin=pipe, stdout=pipe, stderr=pipe, text=True, encoding="utf-8",
                             errors="replace", start_new_session=posix)
    except OSError as e:
        return 127, "", str(e)
    try:
        if posix:
            watch = subprocess.Popen([sys.executable, "-I", "-c", WATCH, str(p.pid), str(timeout + 5)], stdin=pipe,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        out, err = p.communicate(stdin_text if stdin_text is not None else "", timeout=timeout)
        return p.returncode, out, err
    except subprocess.TimeoutExpired:
        end_tree(p)
        p.communicate()
        return 124, "", f"timeout after {timeout} s"
    finally:
        if watch:
            watch.stdin.close()
            watch.wait()


def last_line(text):
    """The last non-empty line of a text (for a one-line problem), or "" when there is none."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    return lines[-1][:300] if lines else ""


def hook_entries(hooks):
    """Each hook command of a parsed .agents/hooks.json.

    Args:
        hooks: the parsed file: {group: {event: [entry]}}; an entry is a command or {"matcher", "hooks": [command]}.

    Returns:
        A list of (event, matcher or None, command text, timeout seconds).
    """
    out = []
    for group in hooks.values():
        for event, entries in group.items():
            for entry in entries:
                for h in entry.get("hooks", [entry]):
                    out.append((event, entry.get("matcher"), h.get("command", ""), int(h.get("timeout", 30))))
    return out


def without_optional_calls(event, command):
    """The command with each exact OPTIONAL_CALLS text removed, for the SessionStart hook only.

    Args:
        event: the hook event, such as "SessionStart".
        command: the command text.

    Returns:
        The command text; a call is removed only when "; " + its exact text is in the command once, and no "\\" is
        right before that ";" (bash reads "\\;" as a plain word, so the "[" would not start a statement).
    """
    if event != "SessionStart":
        return command
    for call in OPTIONAL_CALLS:
        at = command.find("; " + call)
        if command.count("; " + call) == 1 and (at == 0 or command[at - 1] != "\\"):
            command = command.replace("; " + call, ";")
    return command


def command_paths(command, agents_dir):
    """The script paths a hook command names, resolved as bash would from agents_dir (a "cd X" moves the base).

    Args:
        command: the command text.
        agents_dir: the folder AG runs the hook in (.agents).

    Returns:
        A list of absolute Paths.
    """
    base, paths = Path(agents_dir), []
    tokens = shlex.split(command)
    for i, tok in enumerate(tokens):
        if tok == "cd" and i + 1 < len(tokens):
            base = base / tokens[i + 1]
        elif PATH_TOKEN.match(tok):
            paths.append(Path(os.path.normpath(base / tok)))
    return paths


def named_paths(root):
    """The paths that the AG files of a clone name, by kind.

    Args:
        root: the clone folder.

    Returns:
        A dict {"hooks": set, "rules": set, "ag_setup": set} of paths relative to root (forward slashes). A file that is
        missing adds nothing (its own absence is a hooks.json or ag_setup.sh path, or the rules folder is empty).
    """
    found = {"hooks": set(), "rules": set(), "ag_setup": {"scripts/ag_setup.sh"}}
    hooks_file = root / ".agents/hooks.json"
    if hooks_file.is_file():
        for event, _, cmd, _ in hook_entries(json.loads(hooks_file.read_text(encoding="utf-8"))):
            for p in command_paths(without_optional_calls(event, cmd), root / ".agents"):
                found["hooks"].add(Path(os.path.relpath(p, root)).as_posix())
    for rule in sorted((root / ".agents/rules").glob("*.md")):
        found["rules"].update(RULE_PATH.findall(rule.read_text(encoding="utf-8")))
    ag = root / "scripts/ag_setup.sh"
    if ag.is_file():
        found["ag_setup"].update(AG_RUN.findall(ag.read_text(encoding="utf-8")))
    return found


def path_problems(root, phase, needs_install):
    """Check that the named paths exist; return the FAIL lines.

    Args:
        root: the clone folder.
        phase: "before install" or "after install".
        needs_install: a list that gets each rule or ag_setup.sh path missing before the install.

    Returns:
        A list of problem lines.
    """
    problems = []
    for kind, rels in named_paths(root).items():
        for rel in sorted(r for r in rels if not (root / r).exists()):
            if kind == "hooks":
                problems.append(f"{phase}: .agents/hooks.json runs {rel}, which a fresh clone does not have "
                                "(AG runs the hooks before any install; a hook that cannot start fails open)")
            elif phase == "before install":
                needs_install.append(rel)
            else:
                problems.append(f"{phase}: {rel} (named in {'.agents/rules' if kind == 'rules' else 'scripts/ag_setup.sh'}) "
                                "is still missing after scripts/check.sh --kit-install")
    return problems


def pretool_event(root, call_id, name, args):
    """An AG PreToolUse event (the shape scripts/agy_pretool_guard.py reads) as JSON text."""
    return json.dumps({"hookEventName": "PreToolUse", "cwd": str(root), "workspacePaths": [str(root)],
                       "toolCall": {"id": call_id, "name": name, "args": args}})


def stop_event(root):
    """An AG Stop event at the end of a turn (the shape scripts/agy_stop_guard.py reads) as JSON text."""
    return json.dumps({"hookEventName": "Stop", "terminationReason": "NO_TOOL_CALL", "continuationActive": False,
                       "cwd": str(root), "workspacePaths": [str(root)]})


def decision(stdout):
    """The decision and reason of a hook's JSON answer, or (None, the text) when it is not one JSON object."""
    try:
        data = json.loads(stdout.strip())
    except ValueError:
        return None, last_line(stdout)
    if not isinstance(data, dict):
        return None, last_line(stdout)
    return data.get("decision"), str(data.get("reason", ""))


def judge(label, want, rc, out, err):
    """Compare one hook run with the wanted decision; return a problem line or None.

    Args:
        label: what was run, for the line.
        want: "allow", "deny", "continue", or None (SessionStart: exit 0 is enough).
        rc: the exit code of the run.
        out: its stdout.
        err: its stderr.

    Returns:
        A problem line, or None when the run is as wanted.
    """
    if rc != 0:
        return f"{label}: exit {rc} (AG fails open on a non-zero exit): {last_line(err) or last_line(out)}"
    if want is None:
        return None
    got, reason = decision(out)
    if got != want:
        return f"{label}: decision {got!r}, wanted {want!r}: {reason or last_line(err)}"
    if want == "deny" and (any(e in reason for e in GUARD_ERRORS) or "personal data" not in reason):
        return f"{label}: not blocked by the personal-data check: {reason[:200]}"
    return None


def hook_cases(root, event, matcher):
    """The sample runs for one hook event: (label, stdin text, wanted decision, file to create first or None).

    Args:
        root: the clone folder.
        event: the hook event name.
        matcher: the PreToolUse tool-name pattern, or None.

    Returns:
        A list of cases; an unknown event gets one empty run that must exit 0.
    """
    if event == "PreToolUse":
        cases = [("benign read", pretool_event(root, "smoke-read", "view_file", {"AbsolutePath": str(root / "README.md")}),
                  "allow", None),
                 ("write of invented personal data", pretool_event(root, "smoke-write", "write_to_file", {
                     "TargetFile": str(root / "notes/contact.md"), "CodeContent": PII_TEXT}), "deny", None)]
        names = {"benign read": "view_file", "write of invented personal data": "write_to_file"}
        return [c for c in cases if matcher is None or re.fullmatch(matcher, names[c[0]])]
    if event == "Stop":
        return [("clean tree", stop_event(root), "allow", None),
                ("untested code file", stop_event(root), "continue", "smoke_probe.py")]
    return [("session start" if event == "SessionStart" else "run", "{}", None, None)]


def hook_problems(root, env, bash, phase):
    """Run each .agents/hooks.json command with its sample events; return the problem lines.

    Args:
        root: the clone folder.
        env: the environment for the hooks.
        bash: the bash program.
        phase: "before install" or "after install".

    Returns:
        A list of problem lines.
    """
    problems = []
    try:
        hooks = json.loads((root / ".agents/hooks.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"{phase}: .agents/hooks.json cannot be read: {e}"]
    for event, matcher, cmd, timeout in hook_entries(hooks):
        if matcher is not None and not all(re.fullmatch(matcher, t) for t in ("view_file", "write_to_file")):
            problems.append(f"{phase}: the PreToolUse matcher does not match view_file and write_to_file: {matcher}")
        for label, stdin_text, want, probe in hook_cases(root, event, matcher):
            if probe:
                (root / probe).write_text("print('smoke probe')\n", encoding="utf-8")
            try:
                rc, out, err = run([bash, "-c", cmd], root / ".agents", env, timeout, stdin_text)
            finally:
                if probe:
                    (root / probe).unlink()
            problem = judge(f"{phase}: {event} hook `{cmd}` ({label})", want, rc, out, err)
            if problem:
                problems.append(problem)
    return problems


def skill_problems(root):
    """Check that .agents/skills holds each kit skill file the lock lists, with the text of .claude/skills.

    Args:
        root: the clone folder (after scripts/ag_setup.sh).

    Returns:
        A list of problem lines.
    """
    lock = json.loads((root / ".check.lock").read_text(encoding="utf-8"))
    want = sorted(r for r in lock.get("files", {}) if r.startswith(".claude/skills/"))
    if not want:
        return ["the fixture's .check.lock lists no kit skill file (the sync brought no skills)"]
    problems = []
    for rel in want:
        copy = root / ".agents/skills" / rel[len(".claude/skills/"):]
        if not copy.is_file():
            problems.append(f"scripts/ag_setup.sh: .agents/skills lacks {copy.relative_to(root).as_posix()}")
        elif (root / rel).is_file() and copy.read_bytes() != (root / rel).read_bytes():
            problems.append(f"scripts/ag_setup.sh: {copy.relative_to(root).as_posix()} differs from {rel}")
    return problems


def smoke_env(tmp):
    """The environment for every step: an empty kit cache and an invented denylist in tmp, no GIT_* variables of a caller.

    Args:
        tmp: the temporary folder.

    Returns:
        The environment dict.
    """
    deny = tmp / "denylist.txt"
    deny.write_text(DENYLIST_WORD + "\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"ARCHIMEDES_KIT_CACHE": str(tmp / "kit-cache"), "PII_GUARD_DENYLIST": "",
                "PII_GUARD_DENYLIST_FILE": str(deny), "CHECK_TERMS": "", "CHECK_TERMS_FILE": str(tmp / "no-terms.txt"),
                # No clean-up in the background after a commit: a clone of the same folder can fail on it.
                "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "maintenance.auto", "GIT_CONFIG_VALUE_0": "false",
                "GIT_CONFIG_KEY_1": "gc.auto", "GIT_CONFIG_VALUE_1": "0",
                "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "1", "PYTHONUTF8": "1"})
    return env


def kit_source(kit, tmp, env):
    """Make the repo that the install step reads: a plain copy of the kit commit, with a branch at it.

    pip makes a partial clone (--filter=blob:none) of its source. In a partial clone git fetches each missing object from the
    source, and that fetch can start the next one. The kit folder can be a shallow clone or a worktree that another program
    fetches into, so the install reads this copy: it changes no more, and it has every file of its commit.

    Args:
        kit: the kit folder.
        tmp: the temporary folder.
        env: the environment.

    Returns:
        (the folder of the copy, a problem line or None).
    """
    copy, commit = tmp / "kit-source", run(["git", "rev-parse", "HEAD"], kit, env)[1].strip()
    copy.mkdir()
    for cmd in (["git", "init", "-q", "-b", "kit"], ["git", "fetch", "-q", "--depth", "1", kit.resolve().as_uri(), "HEAD"],
                ["git", "reset", "-q", "--hard", "FETCH_HEAD"]):
        rc, out, err = run(cmd, copy, env)
        if rc != 0:
            return copy, f"kit source: `{' '.join(cmd[:2])}` exit {rc}: {last_line(err) or last_line(out)}"
    rc, out, err = run(["git", "rev-list", "--objects", "--missing=print", "HEAD"], copy, env)
    if rc != 0 or "\n?" in "\n" + out or run(["git", "rev-parse", "HEAD"], copy, env)[1].strip() != commit:
        return copy, f"kit source: the copy does not have every object of {commit[:8]}: {last_line(err)}"
    return copy, None


def make_fixture(kit, tmp, env):
    """Make the invented project, sync the kit into it in cached mode, point its lock at the kit folder, commit.

    Args:
        kit: the kit folder.
        tmp: the temporary folder.
        env: the environment.

    Returns:
        (the project folder, a problem line or None).
    """
    proj = tmp / "fixture"
    proj.mkdir()
    (proj / "README.md").write_text(FIXTURE_README, encoding="utf-8", newline="\n")
    steps = [["git", "init", "-q", "-b", "main"], ["git", "add", "-A"], ["git", *GIT_ID, "commit", "-q", "-m", "Fixture"],
             [sys.executable, str(kit / "scripts/sync_baseline.py"), "--baseline", str(kit), "--mode", "cached", "--apply",
              *FIXTURE_ARGS]]
    for cmd in steps:
        rc, out, err = run(cmd, proj, env)
        if rc != 0:
            return proj, f"fixture: `{' '.join(cmd[:4])}` exit {rc}: {last_line(err) or last_line(out)}"
    lock_file = proj / ".check.lock"
    lock = json.loads(lock_file.read_text(encoding="utf-8"))
    if lock.get("mode") != "cached":
        return proj, "fixture: the sync with --mode cached wrote a lock without \"mode\": \"cached\""
    source, problem = kit_source(kit, tmp, env)
    if problem:
        return proj, problem
    lock["kit_url"] = source.resolve().as_uri()  # the install takes this kit commit, not GitHub
    lock_file.write_text(json.dumps(lock, indent=1) + "\n", encoding="utf-8", newline="\n")
    for cmd in (["git", "add", "-A"], ["git", *GIT_ID, "commit", "-q", "-m", "Kit sync (cached mode)"]):
        rc, out, err = run(cmd, proj, env)
        if rc != 0:
            return proj, f"fixture: `{' '.join(cmd[:3])}` exit {rc}: {last_line(err) or last_line(out)}"
    return proj, None


def timed(label, fn, *args):
    """Run fn(*args), print a TIME line for it, and return its result."""
    start = time.monotonic()
    result = fn(*args)
    print(f"TIME  {label} {time.monotonic() - start:.1f} s", flush=True)
    return result


def install_step(clone, env, bash):
    """Run the kit install as README.md names it (scripts/check.sh --kit-install); return problem lines."""
    rc, out, err = run([bash, "scripts/check.sh", "--kit-install"], clone, env)
    print(f"NOTE  kit install: {last_line(out) or last_line(err)}")
    return [] if rc == 0 else [f"scripts/check.sh --kit-install exit {rc}: {last_line(err) or last_line(out)}"]


def ag_setup_step(clone, env, bash, phase):
    """Run scripts/ag_setup.sh as AG does at session start, then check the skill copies.

    Args:
        clone: the clone folder.
        env: the environment.
        bash: the bash program.
        phase: "before install" (skipped with a NOTE when a fresh clone has no ag_setup.sh) or "after install".

    Returns:
        A list of problem lines.
    """
    if phase == "before install" and not (clone / "scripts/ag_setup.sh").is_file():
        print("NOTE  before install: no scripts/ag_setup.sh in the fresh clone; it runs after the install")
        return []
    rc, out, err = run([bash, "scripts/ag_setup.sh"], clone, env)
    if rc != 0:
        return [f"{phase}: scripts/ag_setup.sh exit {rc}: {last_line(err) or last_line(out)}"]
    return [f"{phase}: {p}" for p in skill_problems(clone)]


def check_runs(clone, env, bash, count):
    """Run scripts/check.sh (the full lane) count times in the clone.

    Args:
        clone: the clone folder.
        env: the environment.
        bash: the bash program.
        count: how many runs.

    Returns:
        A list of problem lines, one per failed run.
    """
    problems = []
    for n in range(1, count + 1):
        start = time.monotonic()
        rc, out, err = run([bash, "scripts/check.sh"], clone, env, CHECK_TIMEOUT_S)
        print(f"TIME  check.sh run {n} of {count}: {time.monotonic() - start:.1f} s, {last_line(out)}", flush=True)
        if rc != 0:
            fails = [ln.strip() for ln in (out + err).splitlines() if re.match(r"\s*FAIL\b", ln) or "WinError" in ln]
            problems.append(f"check.sh run {n} of {count} exit {rc}: {' | '.join(fails[:6])[:600] or last_line(err)}")
    return problems


def smoke(kit, tmp, bash, runs):
    """The whole smoke run in tmp; return the problem lines.

    Args:
        kit: the kit folder.
        tmp: the temporary folder.
        bash: the bash program.
        runs: how many times to run scripts/check.sh at the end.

    Returns:
        A list of problem lines.
    """
    env = smoke_env(tmp)
    proj, problem = timed("fixture sync", make_fixture, kit, tmp, env)
    if problem:
        return [problem]
    clone = tmp / "clone"
    rc, out, err = run(["git", "clone", "-q", str(proj), str(clone)], tmp, env)
    if rc != 0:
        return [f"git clone of the fixture exit {rc}: {last_line(err)}"]
    needs = []
    problems = path_problems(clone, "before install", needs)
    problems += timed("hooks before install", hook_problems, clone, env, bash, "before install")
    problems += timed("ag_setup.sh before install", ag_setup_step, clone, env, bash, "before install")
    if needs:
        print(f"NOTE  needs install (named by AG rules or ag_setup.sh, absent in a fresh clone): {', '.join(sorted(set(needs)))}")
    problems += timed("kit install", install_step, clone, env, bash)
    problems += path_problems(clone, "after install", [])
    problems += timed("hooks after install", hook_problems, clone, env, bash, "after install")
    problems += timed("ag_setup.sh after install", ag_setup_step, clone, env, bash, "after install")
    if runs:
        problems += check_runs(clone, env, bash, runs)
    return problems


def process_cases(ok):
    """Self-test of run(): no process of a command stays, at the timeout, at a normal end and when this script is killed.

    Args:
        ok: the function that records a failed case (name, condition).
    """
    bash = shutil.which("bash")
    loop = "while :; do echo x >> beat; sleep 0.1; done"   # a process that still lives makes the file longer

    def stops(folder):
        """True when the file has a first beat and then does not grow."""
        time.sleep(0.5)
        size = (folder / "beat").stat().st_size if (folder / "beat").is_file() else 0
        time.sleep(1)
        return size > 0 and (folder / "beat").stat().st_size == size

    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        ok("a timeout is exit code 124", run([bash, "-c", f"({loop}) & {loop}"], d, None, timeout=2)[0] == 124)
        ok("a timeout ends the children too", stops(d))
        if os.name == "nt":
            print("SKIP  a killed script ends its command: not on Windows (a CI job ends its own processes)")
            return
        (d / "beat").unlink()
        ok("a normal end", run([bash, "-c", f"({loop}) >/dev/null 2>&1 & sleep 0.5"], d, None, timeout=20)[0] == 0)
        ok("a normal end leaves no child", stops(d))
        (d / "beat").unlink()
        code = f"import sys; sys.path.insert(0, {str(KIT / 'scripts')!r}); import release_smoke as r; r.run([{bash!r}, '-c', '({loop}) & {loop}'], {t!r}, None)"
        script = subprocess.Popen([sys.executable, "-c", code])
        time.sleep(2)
        script.kill()
        script.wait()
        ok("a killed script ends its command and the children", stops(d))


def source_cases(ok):
    """Self-test of kit_source(): from a shallow clone, the copy has each object, and a partial clone of it checks out.

    Args:
        ok: the function that records a failed case (name, condition).
    """
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_NO_LAZY_FETCH": "1"}
        (d / "full").mkdir()
        run(["git", "init", "-q", "-b", "main"], d / "full", env)
        for n in ("1", "2", "3"):
            (d / "full/a.txt").write_text(n, encoding="utf-8")
            run(["git", "add", "-A"], d / "full", env)
            run(["git", *GIT_ID, "commit", "-q", "-m", n], d / "full", env)
        run(["git", "clone", "-q", "--depth", "2", (d / "full").as_uri(), str(d / "shallow")], d, env)
        run(["git", "checkout", "-q", "--detach", "HEAD~1"], d / "shallow", env)
        want = run(["git", "rev-parse", "HEAD"], d / "shallow", env)[1].strip()
        copy, problem = kit_source(d / "shallow", d, env)
        ok("the kit source of a shallow clone at a detached commit", problem is None)
        run(["git", "clone", "-q", "--filter=blob:none", copy.as_uri(), str(d / "pip")], d, env, timeout=30)
        rc = run(["git", "checkout", "-q", want], d / "pip", env, timeout=30)[0]
        ok("a partial clone of it, as pip makes", rc == 0 and (d / "pip/a.txt").read_text(encoding="utf-8") == "2")


def judge_cases(ok):
    """Self-test of judge(): what each answer of a hook counts as.

    Args:
        ok: the function that records a failed case (name, condition).
    """
    ok("judge: exit 2 fails open", "fails open" in (judge("x", "allow", 2, "", "can't open file") or ""))
    ok("judge: allow", judge("x", "allow", 0, '{"decision":"allow"}', "") is None)
    ok("judge: deny", judge("x", "deny", 0, '{"decision":"deny","reason":"1 finding(s) of personal data"}', "") is None)
    ok("judge: another deny is no PII block", "personal-data" in (judge("x", "deny", 0, '{"decision":"deny","reason":"no"}', "") or ""))
    ok("judge: guard error is no block", "personal-data" in (judge("x", "deny", 0, json.dumps(
        {"decision": "deny", "reason": "agy_pretool_guard error (ImportError): x"}), "") or ""))
    ok("judge: wrong decision", "wanted 'deny'" in (judge("x", "deny", 0, '{"decision":"allow"}', "") or ""))
    ok("judge: not JSON", "None" in (judge("x", "allow", 0, "oops", "") or ""))
    ok("judge: session start needs exit 0 only", judge("x", None, 0, "", "") is None)


def self_test():
    """Check the parsers and the hook judge on invented inputs; print SMOKE TEST PASS or the failed cases.

    Returns:
        The exit code: 0 when every case passes, else 1.
    """
    bad = []

    def ok(name, cond):
        """Record a failed case."""
        if not cond:
            bad.append(name)

    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        agents = root / ".agents"
        ok("cd .. moves the base", command_paths("cd .. && bash scripts/a.sh >/dev/null 2>&1 || true", agents)
           == [Path(os.path.normpath(root / "scripts/a.sh"))])
        ok("../ resolves from .agents", command_paths("python3 ../scripts/b.py", agents) == [Path(os.path.normpath(root / "scripts/b.py"))])
        ok("no path in a plain command", command_paths("true", agents) == [])
        fu, ag = OPTIONAL_CALLS
        rel = {"scripts/first_use_check.py", "scripts/ag_setup.sh"}

        def named(event, cmd):
            """The script paths of cmd after the optional calls are removed, relative to root."""
            return {Path(os.path.relpath(p, root)).as_posix() for p in command_paths(without_optional_calls(event, cmd), agents)}
        exact = f"cd .. && true; {fu} {ag} bash scripts/k.sh x; true"
        ok("exact optional calls are left out", named("SessionStart", exact) == {"scripts/k.sh"})
        for name, cmd in (("1-char change", exact.replace("grep 'WARN'", "grep 'WARM'")),
                          ("1-char change in the guard", exact.replace("[ ! -f scripts/first_use", "[ ! -e scripts/first_use")),
                          ("no '; ' before the call", f"cd .. && true;{fu} {ag}"),
                          ("call at the start", f"cd .. && {fu} true; {ag}")):
            ok(name, named("SessionStart", cmd) & rel)
        ok("1-char change keeps ag_setup", "scripts/ag_setup.sh" in named("SessionStart", exact.replace("'WARN'", "'WARM'")))
        ok("no '; ' keeps first_use_check", "scripts/first_use_check.py" in named("SessionStart", f"cd .. && true;{fu}"))
        ok("another hook keeps both", named("PreToolUse", exact) >= rel)
        ok("an escaped ';' keeps the path", named("SessionStart", f"cd .. && false \\; {fu}") & rel)
        ok("a second copy keeps the path", "scripts/ag_setup.sh" in named("SessionStart", f"cd .. && x; {ag} y; {ag}"))
        (agents / "rules").mkdir(parents=True)
        (root / "scripts").mkdir()
        (agents / "hooks.json").write_text(json.dumps({"g": {
            "SessionStart": [{"type": "command", "command": "cd .. && bash scripts/s.sh", "timeout": 5}],
            "PreToolUse": [{"matcher": "view_file|write_to_file", "hooks": [{"command": "python3 ../scripts/p.py"}]}]}}))
        (agents / "rules/r.md").write_text("Run `scripts/c.sh --status`; read `.claude/skills/x/SKILL.md`.\n"
                                           "    python3 <kit>/scripts/k.py\n", encoding="utf-8")
        (root / "scripts/ag_setup.sh").write_text("# Run: bash scripts/ag_setup.sh. Idempotent.\n"
                                                 "python3 scripts/q.py --status\n[ -f scripts/opt.py ]\n", encoding="utf-8")
        (root / "scripts/s.sh").write_text("", encoding="utf-8")
        found = named_paths(root)
        ok("hook paths", found["hooks"] == {"scripts/s.sh", "scripts/p.py"})
        ok("rule paths skip <kit>/", found["rules"] == {"scripts/c.sh", ".claude/skills/x/SKILL.md"})
        ok("ag_setup paths: run scripts only", found["ag_setup"] == {"scripts/ag_setup.sh", "scripts/q.py"})
        needs = []
        before = path_problems(root, "before install", needs)
        ok("a missing hook path fails before install", len(before) == 1 and "scripts/p.py" in before[0])
        ok("rule and ag_setup paths need install", sorted(needs) == [".claude/skills/x/SKILL.md", "scripts/c.sh", "scripts/q.py"])
        ok("after install they fail", len(path_problems(root, "after install", [])) == 4)
        ok("matcher filters cases", [c[0] for c in hook_cases(root, "PreToolUse", "view_file")] == ["benign read"])
    judge_cases(ok)
    ok("PII text has the SSN shape", re.search(r"\d{3}-\d{2}-\d{4}", PII_TEXT) is not None)
    process_cases(ok)
    source_cases(ok)
    for name in bad:
        print(f"FAIL  {name}")
    print("SMOKE TEST PASS" if not bad else f"SMOKE TEST FAIL: {len(bad)} case(s)")
    return 1 if bad else 0


def main():
    """The command line: the smoke run, or --test.

    Returns:
        The exit code: 0 on a pass, else 1.
    """
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--kit", default=str(KIT), help="the kit folder to test (default: the repo that holds this script)")
    ap.add_argument("--check-runs", type=int, default=0, help="run scripts/check.sh this many times in the fresh clone")
    ap.add_argument("--keep", action="store_true", help="keep the temporary folder and print its path")
    ap.add_argument("--test", action="store_true", help="self-test of the parsers and checks")
    a = ap.parse_args()
    if a.test:
        return self_test()
    kit, bash = Path(a.kit).resolve(), shutil.which("bash")
    if not bash:
        print("RELEASE SMOKE FAIL: no bash on PATH (on Windows: Git Bash)")
        return 1
    rc, dirty, _ = run(["git", "status", "--porcelain", "--untracked-files=no"], kit, None)
    if rc != 0 or dirty.strip():
        print(f"RELEASE SMOKE FAIL: {kit} is not a git work tree without uncommitted tracked changes (the install takes HEAD)")
        return 1
    print(f"NOTE  kit {kit} at {run(['git', 'rev-parse', '--short', 'HEAD'], kit, None)[1].strip()}; bash {bash}")
    tmp = Path(tempfile.mkdtemp(prefix="release-smoke-"))
    start = time.monotonic()
    try:
        problems = smoke(kit, tmp, bash, a.check_runs)
    finally:
        if a.keep:
            print(f"NOTE  kept {tmp}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    for p in problems:
        print(f"FAIL  {p}")
    print(f"TIME  release smoke {time.monotonic() - start:.1f} s")
    print("RELEASE SMOKE PASS" if not problems else f"RELEASE SMOKE FAIL: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
