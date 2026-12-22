#!/usr/bin/env python3
"""The baseline sync of the kit fleet test (scripts/fleet_test.sh): runs the BASELINE kit's own sync_baseline.py, but
leaves out each kit file that the candidate kit lists as moved and that the app owns (plan
docs/plans/2026-12-17-fleet-test-moved-baseline.md).

An app owns a file when the file is in the app and is not in the "files" of its .check.lock. The baseline sync then
keeps the app's own copy, unlocked, as the candidate sync does. Every other file, and every other reason for the sync
to stop, is as in the baseline kit.

Usage (from the app folder):
    python3 fleet_base_sync.py --base-scripts KIT_BASE/scripts --moved-file FILE -- SYNC ARGS...
        FILE: the candidate kit's MOVED_FILES, one path on each line (fleet_test.sh reads them in its own process).
    python3 fleet_base_sync.py --test
Isolation: only the baseline kit's scripts folder is on sys.path when sync_baseline is imported (this file's own folder
is removed), so each helper module (check_lock, sync_merge, ...) is the baseline's; their paths go to stdout.
Prevents: a fleet test that cannot judge an app that now owns a file the old kit still copies (anax, kit v2.2.0), and a
baseline lane that runs any candidate code.
Network: none. Writes: the app's files through the baseline sync (--apply). Credentials: none.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REFUSED = ("tuned", "unknown")  # the copy_state values on which the baseline sync stops for an unlocked kit file


def left_out(moved, copy_files, root, state):
    """The paths of copy_files that the baseline sync must not write: moved in the candidate kit, owned by the app, and
    refused by the baseline sync (the same test as its unlocked_kit_files: the copy differs and is no earlier kit copy).

    Args:
        moved: the candidate kit's MOVED_FILES (iterable of paths).
        copy_files: the baseline kit's COPY_FILES.
        root: the app folder (pathlib.Path).
        state: a function of a path that gives the baseline sync's copy_state ("same", "older", "tuned", "unknown", ...).
    Returns:
        A sorted list of paths; empty when the lock is missing or broken (the baseline sync then decides, as before).
    """
    try:
        data = json.loads((root / ".check.lock").read_text(encoding="utf-8"))
        locked = data["files"]
        if not isinstance(locked, dict):
            return []
    except (OSError, ValueError, KeyError, TypeError):
        return []
    moved = set(moved)
    return sorted(f for f in copy_files if f in moved and (root / f).is_file() and f not in locked
                  and state(f) in REFUSED)


def run(base_scripts, moved_file, sync_args):
    """Import the baseline sync with only base_scripts on sys.path, drop the left-out paths, and run its main.

    Args:
        base_scripts: the baseline kit's scripts folder.
        moved_file: a file with the candidate kit's MOVED_FILES, one on each line.
        sync_args: the arguments for the baseline sync_baseline.py.
    Returns:
        The exit code of the baseline sync.
    """
    moved = [ln.strip() for ln in pathlib.Path(moved_file).read_text(encoding="utf-8").splitlines() if ln.strip()]
    base_scripts = os.path.abspath(base_scripts)
    sys.path[:] = [base_scripts] + [p for p in sys.path if p not in ("", HERE, os.getcwd())]
    import sync_baseline as sb  # noqa: E402 - the baseline kit's copy, by the path set above
    sys.argv = [os.path.join(base_scripts, "sync_baseline.py"), *sync_args]
    root = pathlib.Path.cwd()
    args = sb.parse_args()
    owner = sb.project_owner(root, args)
    base = pathlib.Path(args.baseline)  # a local kit folder (fleet_test.sh passes its baseline worktree)
    drop = left_out(moved, sb.COPY_FILES, root, lambda rel: sb.copy_state(base, root, rel, owner)[0])
    sb.COPY_FILES[:] = [f for f in sb.COPY_FILES if f not in drop]
    print("NOTE baseline leaves out (moved, app-owned): " + (", ".join(drop) if drop else "none"))
    for name in ("sync_baseline", "check_lock", "sync_merge", "kit_config"):
        mod = sys.modules.get(name)
        if mod is not None:
            print(f"NOTE baseline module {name}: {mod.__file__}")
    try:
        sb.main()
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    return 0


def _git(cwd, *args):
    """Run git in cwd with a fixed identity and no user config; return stdout."""
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", "-C", str(cwd), "-c", "user.email=t@example.invalid", "-c", "user.name=t",
                           "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, text=True, env=env).stdout


def _self(cwd, *args):
    """Run this script in cwd (a separate process, as fleet_test.sh does); return (exit code, output). No -I and no
    PYTHONSAFEPATH: this folder is then on sys.path at the start, so the isolation cases test this script's own removal."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONSAFEPATH", "PYTHONPATH")}
    p = subprocess.run([sys.executable, os.path.abspath(__file__), *args], cwd=cwd, capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


MOVED = "docs/standards/app-ui-standard.md"  # the self-test's moved file (anax owns it since #407)


class Cases:
    """The self-test's results: ok() prints one line per case and counts the failures."""

    def __init__(self):
        """Start with no failure."""
        self.fails = 0

    def ok(self, name, got, want):
        """Print an ok or FAIL line for one case.

        Args:
            name: the case.
            got: the result.
            want: the expected result.
        """
        self.fails += got != want
        print(f"{'ok  ' if got == want else 'FAIL'} {name}" + ("" if got == want else f" (got {got!r}, want {want!r})"))


def _unit_cases(ok):
    """The cases of left_out and of the isolation of the baseline modules (no git, no kit tag).

    Args:
        ok: Cases.ok.
    """
    moved, kit = MOVED, "scripts/x.py"
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        (root / "docs/standards").mkdir(parents=True)
        (root / "scripts").mkdir()
        (root / moved).write_text("app text\n")
        (root / kit).write_text("app change\n")
        lock = root / ".check.lock"
        lock.write_text(json.dumps({"commit": "0" * 40, "files": {"AGENTS.md": "h"}}))
        tuned = lambda rel: "tuned"  # noqa: E731 - the baseline sync would stop on this copy
        ok("a moved file the app owns is left out", left_out([moved], [moved, kit], root, tuned), [moved])
        ok("an unknown copy (no kit history) is left out", left_out([moved], [moved], root, lambda rel: "unknown"), [moved])
        ok("a copy equal to the kit's is not left out", left_out([moved], [moved], root, lambda rel: "same"), [])
        ok("an earlier kit copy is not left out (the sync replaces it)", left_out([moved], [moved], root, lambda rel: "older"), [])
        ok("a changed kit file that is not moved is not left out", left_out([], [moved, kit], root, tuned), [])
        lock.write_text(json.dumps({"commit": "0" * 40, "files": {moved: "h"}}))
        ok("a moved file the app locks is not left out", left_out([moved], [moved, kit], root, tuned), [])
        lock.write_text(json.dumps({"commit": "0" * 40, "files": {}}))
        ok("a moved file the app does not have is not left out", left_out(["docs/gone.md"], ["docs/gone.md"], root, tuned), [])
        ok("a moved file the baseline does not copy is not left out", left_out([moved], [kit], root, tuned), [])
        lock.write_text("{broken")
        ok("a broken lock: nothing left out", left_out([moved], [moved], root, tuned), [])
        lock.unlink()
        ok("no lock: nothing left out", left_out([moved], [moved], root, tuned), [])
        # Isolation: a baseline kit with no sync_merge must not get the candidate's (this folder's) copy.
        base = root / "kit-base" / "scripts"
        base.mkdir(parents=True)
        (base / "sync_baseline.py").write_text(
            "import sys\nCOPY_FILES = ['a.md']\ntry:\n    import sync_merge\nexcept ImportError:\n    sync_merge = None\n"
            "def parse_args():\n    class A: baseline = '.'\n    return A()\n"
            "def project_owner(root, args):\n    return 'x'\n"
            "def copy_state(base, root, rel, owner):\n    return ('tuned', '')\n"
            "def main():\n    print('MERGE', getattr(sync_merge, '__file__', 'none'))\n    sys.exit(0)\n")
        app = root / "app"
        app.mkdir()
        (app / "moved.txt").write_text("")
        rc, out = _self(app, "--base-scripts", str(base), "--moved-file", "moved.txt", "--")
        ok("the baseline sync runs with no candidate module", (rc, "MERGE none" in out), (0, True))
        ok("the baseline module path is the baseline's", f"NOTE baseline module sync_baseline: {base / 'sync_baseline.py'}" in out, True)


def _end_to_end(ok, kit_root):
    """The real v2.1.0 sync: the plain sync stops on an owned moved file; this wrapper syncs and keeps the app's copy.

    Args:
        ok: Cases.ok.
        kit_root: this kit's folder (it has the v2.1.0 tag).
    """
    moved = MOVED
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        base = root / "kit-base"
        base.mkdir()
        tar = subprocess.run(["git", "-C", str(kit_root), "archive", "v2.1.0"], check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", str(base)], input=tar, check=True)
        _git(base, "init", "-q")
        _git(base, "add", "-A")
        _git(base, "commit", "-q", "-m", "v2.1.0")
        app = root / "app"
        app.mkdir()
        _git(app, "init", "-q")
        args = ["--baseline", str(base), "--name", "Demo", "--repo", "org/demo", "--purpose", "A demo.", "--timezone",
                "UTC", "--owner", "the administrator", "--tier", "full", "--apply"]
        plain = [sys.executable, "-I", str(base / "scripts/sync_baseline.py"), *args]
        p = subprocess.run(plain, cwd=app, capture_output=True, text=True)
        ok("v2.1.0 first sync of the demo app", p.returncode, 0)
        _git(app, "add", "-A")
        _git(app, "commit", "-q", "-m", "synced")
        # The app takes over the moved file (as anax #407 did): its own text, and no lock entry.
        (app / moved).write_text("# The app's own standard\n")
        data = json.loads((app / ".check.lock").read_text())
        data["files"].pop(moved, None)
        (app / ".check.lock").write_text(json.dumps(data, indent=1) + "\n")
        _git(app, "commit", "-q", "-am", "own the standard")
        p = subprocess.run(plain, cwd=app, capture_output=True, text=True)
        ok("the plain v2.1.0 sync stops on the owned moved file", (p.returncode, moved in p.stdout), (2, True))
        (root / "moved.txt").write_text(moved + "\n")
        rc, out = _self(app, "--base-scripts", str(base / "scripts"), "--moved-file", str(root / "moved.txt"), "--", *args)
        ok("the wrapper sync passes", rc, 0)
        ok("the wrapper names the left-out file", f"NOTE baseline leaves out (moved, app-owned): {moved}" in out, True)
        ok("the app keeps its own text", (app / moved).read_text(), "# The app's own standard\n")
        ok("the left-out file is not in the new lock", moved in json.loads((app / ".check.lock").read_text())["files"], False)
        ok("the baseline helpers are v2.1.0's", f"NOTE baseline module check_lock: {base / 'scripts/check_lock.py'}" in out, True)
        # Every other stop still fails the lane: a changed locked kit file stops the wrapper sync with the sync's own code.
        _git(app, "add", "-A")
        _git(app, "commit", "-q", "--allow-empty", "-m", "synced again")
        with open(app / "scripts/check.sh", "a", encoding="utf-8") as fh:
            fh.write("# a project change to a kit file\n")
        rc, out = _self(app, "--base-scripts", str(base / "scripts"), "--moved-file", str(root / "moved.txt"), "--", *args)
        ok("a changed locked kit file still stops the wrapper sync (rc 2)", (rc, "Sync stopped" in out), (2, True))


def self_test():
    """Run the unit cases, then the end-to-end case when this clone has the v2.1.0 tag (else a SKIP line).

    Returns:
        0 when every case passed, else 1.
    """
    # a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)
    cases = Cases()
    _unit_cases(cases.ok)
    kit_root = pathlib.Path(HERE).parent
    try:
        _git(kit_root, "rev-parse", "-q", "--verify", "v2.1.0^{commit}")
        tagged = True
    except subprocess.CalledProcessError:
        tagged = False
        print("SKIP end-to-end v2.1.0 case: no v2.1.0 tag in this clone")
    if tagged:
        _end_to_end(cases.ok, kit_root)  # a git error here is a traceback and a failed self-test, never a SKIP
    print("FLEET BASE SYNC TEST " + ("PASS" if not cases.fails else "FAIL"))
    return 1 if cases.fails else 0


def main(argv):
    """Parse the arguments and run.

    Args:
        argv: --test, or --base-scripts DIR --moved-file FILE -- SYNC ARGS...
    Returns:
        The exit code: the self-test's, the baseline sync's, or 2 on a usage error.
    """
    if argv == ["--test"]:
        return self_test()
    if "--" not in argv:
        print("usage: fleet_base_sync.py --base-scripts DIR --moved-file FILE -- SYNC ARGS... | --test", file=sys.stderr)
        return 2
    i = argv.index("--")
    head, sync_args = argv[:i], argv[i + 1:]
    opts = dict(zip(head[::2], head[1::2], strict=True)) if len(head) == 4 else {}
    if set(opts) != {"--base-scripts", "--moved-file"}:
        print("usage: fleet_base_sync.py --base-scripts DIR --moved-file FILE -- SYNC ARGS... | --test", file=sys.stderr)
        return 2
    return run(opts["--base-scripts"], opts["--moved-file"], sync_args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
