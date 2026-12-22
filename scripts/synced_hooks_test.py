#!/usr/bin/env python3
"""Run every hook command of a synced project, so a hook that needs a kit-only file is caught.

Why: a sync brings a project the hook entries of .claude/settings.json, but only the files in sync_baseline.COPY_FILES.
A hook that imports or calls a kit-only file (scripts/token_log.py, for example) fails in every project; with
"|| exit 2" in its command, that failure blocks every tool call (found in review, 2026-11-30).

What it does: builds a temporary project the way a project gets the kit (scripts/sync_baseline.py --apply from this
checkout, offline, tier full), then runs each hook command of the project's .claude/settings.json (every event and
matcher) with CLAUDE_PROJECT_DIR set to the project and a harmless stdin JSON for the event, with a timeout.
Pass: no command exits 2, crashes (another exit code, or a Python traceback) or runs out of time.
Antigravity (AgHooksInSyncedProject): in a cached project the .agents/hooks.json SessionStart installs the kit
scripts (or says it failed), the PreToolUse hook denies (exit 0, one line) when its script is missing or gives no
decision, and every path that .agents/hooks.json, .agents/rules/*.md and scripts/ag_setup.sh name exists, cached or
tracked.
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
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for _name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(_name, None)

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 60  # seconds for each hook command
GIT = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
# A hook that blocks by design on a project with no remote: its command -> the text that proves the script ran (a
# crash or an import error has other text). The only expected block; no skip for the skill-slice guard.
EXPECTED_BLOCKS = {"stop_check.py": "Work is not on GitHub"}  # the Stop hook: uncommitted work and no upstream branch


def run(args, cwd, **kw):
    """Run a command in cwd with text output; return the finished process."""
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False, **kw)


def build_project(path, *extra):
    """Make the temporary project: a git repo, then the kit synced in from this checkout.

    Args:
        path: an empty folder.
        *extra: more sync_baseline.py arguments (for example "--mode", "cached").
    Returns:
        The finished sync process.
    """
    run(["git", "init", "-q", "-b", "main"], path)
    run(GIT + ["commit", "-q", "--allow-empty", "-m", "init"], path)
    return run([sys.executable, os.path.join(KIT, "scripts", "sync_baseline.py"), "--baseline", KIT, "--name", "Demo",
                "--repo", "org/demo", "--purpose", "A demo.", "--timezone", "UTC", "--owner", "the administrator",
                "--tier", "full", "--apply", *extra], path)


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


def ag_hooks(project):
    """The Antigravity hook commands of the project's .agents/hooks.json: {event: command} (the first entry of each).

    Args:
        project: the project folder.
    Returns:
        A dict of event name to command text.
    """
    with open(os.path.join(project, ".agents", "hooks.json"), encoding="utf-8") as fh:
        entry = json.load(fh)["archimedes-kit-guards"]
    return {"SessionStart": entry["SessionStart"][0]["command"], "PreToolUse": entry["PreToolUse"][0]["hooks"][0]["command"],
            "Stop": entry["Stop"][0]["command"]}


def ag_named_paths(project):
    """Every repo path that .agents/hooks.json, .agents/rules/*.md and scripts/ag_setup.sh name, and the AGENTS.md
    sections the rules quote.

    Args:
        project: the project folder (the kit checkout or a synced project).
    Returns:
        (paths, sections): a sorted list of repo paths and a sorted list of section names.
    """
    paths, sections = set(), set()
    with open(os.path.join(project, ".agents", "hooks.json"), encoding="utf-8") as fh:
        paths.update(re.findall(r"(?:\.\./)?(scripts/[\w.-]+)", fh.read()))
    rules = os.path.join(project, ".agents", "rules")
    for name in sorted(os.listdir(rules)):
        with open(os.path.join(rules, name), encoding="utf-8") as fh:
            text = fh.read()
        for tok in re.findall(r"`([^`\s]+)`", text):
            if tok.startswith(("<", "~", "*", "-")) or "*" in tok or "=" in tok or "://" in tok:
                continue
            if "/" in tok or tok.endswith(".md"):  # a bare script name (`token_log.py`) is the kit checkout's (<kit>/scripts/)
                paths.add(tok)
        for skill in re.findall(r"load the `([^`]+)` skill", text):
            paths.add(f".claude/skills/{skill}/SKILL.md")
        for quoted in re.findall(r"`AGENTS\.md` \(([^)]*)\)", text):
            sections.update(re.findall(r'"([^"]+)"', quoted))
    with open(os.path.join(project, "scripts", "ag_setup.sh"), encoding="utf-8") as fh:
        text = fh.read()
    paths.update(m.rstrip(".") for m in re.findall(r"(?:python3|bash) (scripts/[\w.-]+)", text))
    if ".claude/skills" in text:
        paths.add(".claude/skills")
    return sorted(paths), sorted(sections)


class AgHooksInSyncedProject(unittest.TestCase):
    """Antigravity gets the kit scripts and a fail-closed guard in a synced project, cached or tracked (2026-12-14)."""

    def setUp(self):
        """A temporary folder and an invented name list, so the content check runs offline."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        deny = os.path.join(self.root, "denylist.txt")
        with open(deny, "w", encoding="utf-8") as fh:
            fh.write("ZorbaxInventedName\n")
        self.env = {**os.environ, "PII_GUARD_DENYLIST": "", "PII_GUARD_DENYLIST_FILE": deny, "CHECK_TERMS": "",
                    "CHECK_TERMS_FILE": os.path.join(self.root, "no_terms.txt"),
                    "ARCHIMEDES_KIT_CACHE": os.path.join(self.root, "cache")}

    def tearDown(self):
        """Remove the temporary folder."""
        self.tmp.cleanup()

    def _project(self, *extra):
        """Sync the kit into a new project and commit it, as a fleet repo is after a sync."""
        project = os.path.join(self.root, "proj")
        os.makedirs(project)
        built = build_project(project, *extra)
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        run(["git", "add", "-A"], project)
        run(GIT + ["commit", "-q", "-m", "sync"], project)
        return project

    def _seed_cache(self, project):
        """Put this checkout's scripts in the per-SHA kit cache at the lock commit (what pip --target writes; offline)."""
        with open(os.path.join(project, ".check.lock"), encoding="utf-8") as fh:
            commit = json.load(fh)["commit"]
        cdir = os.path.join(self.env["ARCHIMEDES_KIT_CACHE"], commit)
        shutil.copytree(os.path.join(KIT, "scripts"), os.path.join(cdir, "archimedes_kit"))
        with open(os.path.join(cdir, ".commit"), "w", encoding="utf-8") as fh:
            fh.write(commit + "\n")

    def _ag(self, project, event, payload="", env=None):
        """Run one Antigravity hook as Antigravity does: through a shell, from .agents/, the event JSON on stdin."""
        return run(["/bin/sh", "-c", ag_hooks(project)[event]], os.path.join(project, ".agents"), input=payload,
                   env=env or self.env, timeout=TIMEOUT * 3)

    def _pretool(self, project, env=None):
        """Run the PreToolUse hook on a harmless run_command; return (process, decision dict)."""
        ev = json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "git status", "Cwd": project}},
                         "workspacePaths": [project], "cwd": project})
        r = self._ag(project, "PreToolUse", ev, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)  # Antigravity fails open on a non-zero exit
        self.assertEqual(len(r.stdout.strip().splitlines()), 1, r.stdout)
        return r, json.loads(r.stdout)

    def test_cached_guard_fails_closed_when_its_script_is_missing(self):
        """A fresh cached clone (no kit install yet): the PII guard denies with a one-line reason, never allows."""
        project = self._project("--mode", "cached")
        self.assertFalse(os.path.exists(os.path.join(project, "scripts", "agy_pretool_guard.py")))
        _, res = self._pretool(project)
        self.assertEqual(res["decision"], "deny", res)
        self.assertIn("agy_pretool_guard.py is missing", res["reason"])
        self.assertIn("scripts/check.sh --kit-install", res["reason"])
        stop = self._ag(project, "Stop", json.dumps({"cwd": project, "continuationActive": False}))
        self.assertEqual(stop.returncode, 0, stop.stderr)
        self.assertIn("agy_stop_guard.py is missing", stop.stderr)

    def test_guard_with_no_decision_fails_closed(self):
        """A guard that crashes, prints no protojson, allows with a non-zero exit, or has no python3: deny, one line."""
        project = self._project()
        guard = os.path.join(project, "scripts", "agy_pretool_guard.py")
        for body in ("import sys\nsys.exit(1)\n", "print('not json')\n",
                     "import sys\nprint('{\"decision\":\"allow\"}')\nsys.exit(1)\n",
                     "print('{\"decision\":\"deny\",\"reason\":\"x\"}')\nprint('{\"decision\":\"allow\"}')\n"):
            with open(guard, "w", encoding="utf-8") as fh:
                fh.write(body)
            _, res = self._pretool(project)
            self.assertEqual(res["decision"], "deny", body)
            self.assertIn("gave no decision", res["reason"], body)
        empty = os.path.join(self.root, "empty_path")
        os.makedirs(empty)
        _, res = self._pretool(project, env={**self.env, "PATH": empty})
        self.assertEqual(res["decision"], "deny")
        self.assertIn("gave no decision", res["reason"])

    def test_cached_session_start_says_when_the_install_fails(self):
        """A kit install that fails at session start prints one KIT PACKAGE FAIL line (parity with Claude Code)."""
        project = self._project("--mode", "cached")
        with open(os.path.join(project, ".check.lock"), encoding="utf-8") as fh:
            commit = json.load(fh)["commit"]
        os.makedirs(os.path.join(self.env["ARCHIMEDES_KIT_CACHE"], commit, "archimedes_kit"))  # a broken cache: no pip, no network
        start = self._ag(project, "SessionStart", json.dumps({"cwd": project}))
        self.assertEqual(start.returncode, 0, start.stderr)
        self.assertEqual([ln for ln in start.stdout.splitlines() if ln.startswith("KIT PACKAGE FAIL")], [start.stdout.strip()])
        self.assertFalse(os.path.exists(os.path.join(project, "scripts", "agy_pretool_guard.py")))

    def test_cached_session_start_installs_the_kit_scripts(self):
        """SessionStart runs the kit install and the skills copy; then the guard runs and every named path exists."""
        project = self._project("--mode", "cached")
        self._seed_cache(project)
        start = self._ag(project, "SessionStart", json.dumps({"cwd": project}))
        self.assertEqual(start.returncode, 0, start.stdout + start.stderr)
        for rel in ("scripts/agy_pretool_guard.py", "scripts/agy_stop_guard.py", "scripts/ag_setup.sh"):
            self.assertTrue(os.path.isfile(os.path.join(project, rel)), rel + " was not installed")
        # The hook also runs the skills copy (ag_setup.sh --skills-only) and the first-use check (audit 2026-12-14, item 7).
        self.assertTrue(os.path.isfile(os.path.join(project, ".agents", "skills", "personal-data", "SKILL.md")),
                        "SessionStart did not copy the skills: " + start.stdout + start.stderr)
        resumed = self._ag(project, "SessionStart", json.dumps({"cwd": project, "source": "resume"}))
        self.assertRegex(resumed.stdout, r"(?m)^RESUMED", "the first-use check did not run or lost its stdin: " + resumed.stdout)
        bad = run(["bash", "scripts/ag_setup.sh", "--skills_only"], project, env=self.env, timeout=TIMEOUT)
        self.assertEqual(bad.returncode, 2, "an unknown ag_setup.sh argument must stop before any install")
        _, res = self._pretool(project)
        self.assertEqual(res, {"decision": "allow"})
        self._assert_named_paths(project)
        stubs = os.path.join(self.root, "stubs")  # no network: pip and go do nothing
        os.makedirs(stubs)
        for tool in ("pip", "go"):
            with open(os.path.join(stubs, tool), "w", encoding="utf-8") as fh:
                fh.write("#!/bin/sh\nexit 0\n")
            os.chmod(os.path.join(stubs, tool), 0o700)
        env = {**self.env, "PATH": stubs + os.pathsep + self.env.get("PATH", "")}
        setup = run(["bash", "scripts/ag_setup.sh"], project, env=env, timeout=TIMEOUT)
        self.assertIn("ag_setup: skills synced to .agents/skills", setup.stdout, setup.stdout + setup.stderr)
        self.assertTrue(os.path.isfile(os.path.join(project, ".agents", "skills", "personal-data", "SKILL.md")))

    def test_tracked_project_has_every_named_path(self):
        """A tracked (vendored) project: the guard runs and every path the AG files name exists."""
        project = self._project()
        _, res = self._pretool(project)
        self.assertEqual(res, {"decision": "allow"})
        self._assert_named_paths(project)

    def _assert_named_paths(self, project):
        """Each path the AG files name exists in the project, and each AGENTS.md section they quote is there."""
        paths, sections = ag_named_paths(project)
        self.assertIn("scripts/agy_pretool_guard.py", paths)
        missing = [p for p in paths if not os.path.exists(os.path.join(project, p))]
        self.assertEqual(missing, [], "named by .agents/ or ag_setup.sh but missing in the synced project")
        with open(os.path.join(project, "AGENTS.md"), encoding="utf-8") as fh:
            agents = fh.read()
        self.assertTrue(sections)
        self.assertEqual([s for s in sections if s not in agents], [], "AGENTS.md sections the rules quote")


if __name__ == "__main__":
    unittest.main()
