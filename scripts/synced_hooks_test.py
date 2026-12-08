#!/usr/bin/env python3
"""Run every hook command of a synced project, so a hook that needs a kit-only file is caught.

Why: a sync brings a project the hook entries of .claude/settings.json, but only the files in sync_baseline.COPY_FILES.
A hook that imports or calls a kit-only file (scripts/token_log.py, for example) fails in every project; with
"|| exit 2" in its command, that failure blocks every tool call (found in review, 2026-11-30).

What it does: builds a temporary project the way a project gets the kit (scripts/sync_baseline.py --apply from this
checkout, offline, tier full), then runs each hook command of the project's .claude/settings.json (every event and
matcher) with CLAUDE_PROJECT_DIR set to the project and a harmless stdin JSON for the event, with a timeout.
Pass: no command exits 2, crashes (another exit code, or a Python traceback) or runs out of time.
Expected block: EXPECTED_BLOCKS below (the Stop hook blocks a project with no remote, by design); no skip for any hook.
Run:        python3 scripts/synced_hooks_test.py     (also: python3 -m unittest scripts/synced_hooks_test.py)
Prevents: a kit hook that depends on a kit-only file blocks or breaks every tool call in a synced project
Network: none (the baseline is this checkout, a local folder).
Writes: a temporary folder only.
Credentials: none.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 60  # seconds for each hook command
GIT = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
# A hook that blocks by design on a project with no remote: its command -> the text that proves the script ran (a
# crash or an import error has other text). The only expected block; no skip for the skill-slice guard.
EXPECTED_BLOCKS = {"stop_check.py": "Work is not on GitHub"}  # the Stop hook: uncommitted work and no upstream branch


def run(args, cwd, **kw):
    """Run a command in cwd with text output; return the finished process."""
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False, **kw)


def build_project(path):
    """Make the temporary project: a git repo, then the kit synced in from this checkout.

    Args:
        path: an empty folder.
    Returns:
        The finished sync process.
    """
    run(["git", "init", "-q", "-b", "main"], path)
    run(GIT + ["commit", "-q", "--allow-empty", "-m", "init"], path)
    return run([sys.executable, os.path.join(KIT, "scripts", "sync_baseline.py"), "--baseline", KIT, "--name", "Demo",
                "--repo", "org/demo", "--purpose", "A demo.", "--timezone", "UTC", "--owner", "the administrator",
                "--tier", "full", "--apply"], path)


def hook_input(event, matcher, project):
    """A harmless stdin JSON for one hook entry.

    Args:
        event: the hook event ("PreToolUse", "Stop", "SessionStart").
        matcher: the entry's matcher regex, or None.
        project: the project folder.
    Returns:
        The JSON text.
    """
    note = os.path.join(project, "notes.txt")
    tools = {"Bash": {"command": "ls"}, "Write": {"file_path": note, "content": "hello\n"},
             "Edit": {"file_path": note, "old_string": "a", "new_string": "b"},
             "SendUserFile": {"files": [os.path.join(project, "shot.png")]}}
    base = {"session_id": "synced-hooks-test", "cwd": project, "hook_event_name": event}
    if event == "PreToolUse":
        name = next((n for n in tools if re.match(matcher or ".*", n)), "Bash")
        return json.dumps({**base, "tool_name": name, "tool_input": tools[name]})
    return json.dumps(base)


def hook_commands(project):
    """Every hook command of the project's settings: (event, matcher, command).

    Args:
        project: the project folder.
    Returns:
        A list of tuples.
    """
    with open(os.path.join(project, ".claude", "settings.json"), encoding="utf-8") as f:
        hooks = json.load(f).get("hooks", {})
    return [(event, entry.get("matcher"), h["command"]) for event, entries in hooks.items() for entry in entries
            for h in entry.get("hooks", []) if h.get("type") == "command"]


def run_hook(project, event, matcher, command):
    """Run one hook command as Claude Code does: through a shell, with CLAUDE_PROJECT_DIR set and the input on stdin.

    Args:
        project: the project folder.
        event: the hook event.
        matcher: the entry's matcher regex, or None.
        command: the hook command text.
    Returns:
        A problem text, or "" when the command passed (or is an expected skip).
    """
    env = {**os.environ, "CLAUDE_PROJECT_DIR": project}
    try:
        r = run(["bash", "-c", command], project, input=hook_input(event, matcher, project), env=env, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return f"{event} {matcher}: no answer in {TIMEOUT} s: {command[:80]}"
    proof = next((t for w, t in EXPECTED_BLOCKS.items() if w in command), None)
    if proof and r.returncode == 2 and proof in r.stderr and "Traceback" not in r.stderr:
        return ""
    if r.returncode != 0 or "Traceback" in r.stderr:
        return f"{event} {matcher}: exit {r.returncode}: {command[:80]}\n{(r.stdout + r.stderr)[-600:]}"
    return ""


class SyncedHooks(unittest.TestCase):
    """Every hook command of a synced project passes a harmless input."""

    def test_every_hook_runs_in_a_synced_project(self):
        """Sync the kit into a temporary project, then run each hook command in it."""
        with tempfile.TemporaryDirectory() as tmp:
            project = os.path.realpath(tmp)
            built = build_project(project)
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            commands = hook_commands(project)
            for guard in ("preview_guard",):  # the skill slice guard and the instructions hook are off (the owner, 2026-12-08)
                self.assertTrue(any(guard in c for _, _, c in commands), guard + ": the entry is missing")
            with ThreadPoolExecutor(max_workers=len(commands)) as pool:
                problems = [p for p in pool.map(lambda c: run_hook(project, *c), commands) if p]
            self.assertEqual(problems, [], "\n".join(problems))


class CheckinHookChoice(unittest.TestCase):
    """The SessionStart check-in hook runs only the project's own script, or a real fleet clone's (audit ION-6)."""

    def _command(self):
        """The SessionStart command of this kit's settings.json that names checkin_clones.sh."""
        with open(os.path.join(KIT, ".claude", "settings.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        for entry in data["hooks"]["SessionStart"]:
            for hook in entry["hooks"]:
                if "checkin_clones" in hook["command"]:
                    return hook["command"]
        self.fail("no SessionStart hook runs checkin_clones.sh")

    def _run(self, project):
        """Run the SessionStart check-in command in project and return the finished process."""
        env = {**os.environ, "CLAUDE_PROJECT_DIR": project}
        return run(["bash", "-c", self._command()], project, env=env, timeout=TIMEOUT)

    def _make(self, folder, marker):
        """Write folder/scripts/checkin_clones.sh, a script that prints marker."""
        os.makedirs(os.path.join(folder, "scripts"), exist_ok=True)
        with open(os.path.join(folder, "scripts", "checkin_clones.sh"), "w", encoding="utf-8") as fh:
            fh.write("#!/usr/bin/env bash\necho " + marker + "\n")

    def test_a_folder_that_is_not_a_clone_is_not_run(self):
        """A subfolder with scripts/checkin_clones.sh but no .check.lock must not run; the hook says CHECK-IN FAIL."""
        with tempfile.TemporaryDirectory() as tmp:
            project = os.path.realpath(tmp)
            self._make(os.path.join(project, "stranger"), "STRANGER-RAN")
            out = self._run(project)
            self.assertNotIn("STRANGER-RAN", out.stdout)
            self.assertIn("CHECK-IN FAIL", out.stdout)

    def test_a_fleet_clone_is_run(self):
        """A subfolder with .check.lock runs its own script."""
        with tempfile.TemporaryDirectory() as tmp:
            project = os.path.realpath(tmp)
            clone = os.path.join(project, "clone")
            self._make(clone, "CLONE-RAN")
            with open(os.path.join(clone, ".check.lock"), "w", encoding="utf-8") as fh:
                fh.write("{}\n")
            self.assertIn("CLONE-RAN", self._run(project).stdout)

    def test_the_project_script_wins_and_session_checkin_is_the_fallback(self):
        """The project's own checkin_clones.sh runs first; with none, session_checkin.sh runs."""
        with tempfile.TemporaryDirectory() as tmp:
            project = os.path.realpath(tmp)
            os.makedirs(os.path.join(project, "scripts"))
            with open(os.path.join(project, "scripts", "session_checkin.sh"), "w", encoding="utf-8") as fh:
                fh.write("#!/usr/bin/env bash\necho FALLBACK-RAN\n")
            self.assertIn("FALLBACK-RAN", self._run(project).stdout)
            self._make(project, "OWN-RAN")
            out = self._run(project).stdout
            self.assertIn("OWN-RAN", out)


if __name__ == "__main__":
    unittest.main()
