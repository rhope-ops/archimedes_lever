#!/usr/bin/env python3
"""Self-test for scripts/agy_stop_guard.py, its Stop hook wiring in .agents/hooks.json and .claude/settings.json, and
the .git/check-receipt lock in the Claude PreToolUse hook (.claude/settings.json runs scripts/check.sh --hook).

Usage:
    python3 scripts/agy_stop_guard_test.py

Prevents: regressions in Stop receipt gating and continuationActive anti-loop.
Network: none.
Writes: temporary directories only.
Credentials: none.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for _name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(_name, None)

KIT_ROOT = Path(__file__).resolve().parent.parent
GUARD_SCRIPT = KIT_ROOT / "scripts" / "agy_stop_guard.py"
HOOKS_JSON = KIT_ROOT / ".agents" / "hooks.json"
CLAUDE_SETTINGS = KIT_ROOT / ".claude" / "settings.json"
# The receipt line scripts/check.sh writes (check.sh: echo "$(git rev-parse 'HEAD^{tree}') $lane PASS" >...).
CHECK_SH = '#!/usr/bin/env bash\necho "$(git rev-parse \'HEAD^{tree}\') full PASS" >"$(git rev-parse --git-dir)/check-receipt"\n'

GIT_ID = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid"]


def _run_stop(event, cwd=None):
    """Run agy_stop_guard.py on stdin JSON and return parsed stdout dict.

    Args:
        event: Stop hook event dict.
        cwd: optional working directory.

    Returns:
        Parsed JSON dict from stdout.
    """
    proc = subprocess.run(
        [sys.executable, str(GUARD_SCRIPT)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        cwd=cwd or str(KIT_ROOT),
        timeout=10,
    )
    assert proc.returncode == 0, f"expected exit 0, got {proc.returncode}: {proc.stderr}"
    data = json.loads(proc.stdout.strip())
    assert data.get("decision") in ("allow", "continue"), f"bad decision: {data}"
    return data


def _claude_hook(event_name, tool_name=None):
    """Return the command of the .claude/settings.json hook for event_name (and tool_name for PreToolUse).

    Args:
        event_name: "Stop" or "PreToolUse".
        tool_name: tool name the PreToolUse matcher must match.

    Returns:
        The command string.
    """
    cfg = json.loads(CLAUDE_SETTINGS.read_text(encoding="utf-8"))
    want = "agy_stop_guard.py" if event_name == "Stop" else "check.sh"
    for group in cfg["hooks"][event_name]:
        if tool_name is not None and not re.search(group.get("matcher", ""), tool_name):
            continue
        for h in group["hooks"]:
            if want in h["command"]:
                return h["command"]
    raise AssertionError(f"no {event_name} hook for {tool_name}")


def _run_claude(event_name, event, project, tool_name=None):
    """Run the real .claude/settings.json hook command with Claude Code hook JSON on stdin.

    Args:
        event_name: "Stop" or "PreToolUse".
        event: hook input dict.
        project: CLAUDE_PROJECT_DIR.
        tool_name: tool name for the PreToolUse matcher.

    Returns:
        CompletedProcess.
    """
    return subprocess.run(["sh", "-c", _claude_hook(event_name, tool_name)], input=json.dumps(event),
                          capture_output=True, text=True, cwd=str(project), timeout=30,
                          env={**os.environ, "CLAUDE_PROJECT_DIR": str(project)})


class AgyStopGuardTests(unittest.TestCase):
    """Unit and subprocess tests for scripts/agy_stop_guard.py."""

    def setUp(self):
        """Create a temporary directory for throwaway git repos."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        """Clean up temporary files."""
        self.tmp.cleanup()

    def _init_repo(self, name="repo"):
        """Initialize a repo with origin/main and a dummy scripts/check.sh.

        Args:
            name: subdirectory name inside temp root.

        Returns:
            Path to the initialized repo.
        """
        repo = self.root / name
        repo.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
        (repo / "scripts").mkdir()
        (repo / "scripts" / "check.sh").write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
        (repo / "app.py").write_text("def greet():\n    return 'hi'\n", encoding="utf-8")
        subprocess.run(["git", *GIT_ID, "add", "-A"], cwd=repo, check=True)
        subprocess.run(["git", *GIT_ID, "commit", "-q", "-m", "base"], cwd=repo, check=True)
        subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True)
        return repo

    def test_clean_repo_and_doc_only_edits_allow(self):
        """Clean repo and doc-only edits allow stop without requiring a receipt."""
        repo = self._init_repo()
        self.assertEqual(_run_stop({"cwd": str(repo), "continuationActive": False})["decision"], "allow")
        (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
        self.assertEqual(_run_stop({"cwd": str(repo), "continuationActive": False})["decision"], "allow")

    def test_uncommitted_code_and_missing_receipt_continue(self):
        """Uncommitted code edits or commits without matching check-receipt force continue."""
        repo = self._init_repo()
        (repo / "app.py").write_text("def greet():\n    return 'hello'\n", encoding="utf-8")
        res = _run_stop({"cwd": str(repo), "continuationActive": False})
        self.assertEqual(res["decision"], "continue")
        self.assertIn("uncommitted code", res["reason"].lower())

        subprocess.run(["git", *GIT_ID, "commit", "-qam", "update greet"], cwd=repo, check=True)
        res2 = _run_stop({"cwd": str(repo), "continuationActive": False})
        self.assertEqual(res2["decision"], "continue")
        self.assertIn("receipt", res2["reason"].lower())

        tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
        (repo / ".git" / "check-receipt").write_text(f"{tree} full PASS\n", encoding="utf-8")
        self.assertEqual(_run_stop({"cwd": str(repo), "continuationActive": False})["decision"], "allow")

    def test_continuation_active_and_non_normal_stop_allow(self):
        """continuationActive=True or non-NO_TOOL_CALL terminationReason always allows stop."""
        repo = self._init_repo()
        (repo / "app.py").write_text("def greet():\n    return 'dirty'\n", encoding="utf-8")
        self.assertEqual(_run_stop({"cwd": str(repo), "continuationActive": True})["decision"], "allow")
        self.assertEqual(
            _run_stop({"cwd": str(repo), "continuationActive": False, "terminationReason": "USER_CANCELED"})["decision"],
            "allow",
        )

    def test_single_char_unstaged_filename(self):
        """Unstaged edit to a 1-char code filename (a.py) forces continue."""
        repo = self._init_repo("short")
        (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
        subprocess.run(["git", *GIT_ID, "add", "a.py"], cwd=repo, check=True)
        subprocess.run(["git", *GIT_ID, "commit", "-q", "-m", "add a.py"], cwd=repo, check=True)
        subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True)
        (repo / "a.py").write_text("x = 2\n", encoding="utf-8")
        res = _run_stop({"cwd": str(repo), "continuationActive": False})
        self.assertEqual(res["decision"], "continue")

    def test_removed_option_fails_loudly(self):
        """An argument (the removed --check-stubs) exits 2 instead of passing silently."""
        cli = subprocess.run([sys.executable, str(GUARD_SCRIPT), "--check-stubs"], input="", capture_output=True, text=True, timeout=10)
        self.assertEqual(cli.returncode, 2)
        self.assertIn("--check-stubs was removed", cli.stderr)

    def test_hooks_json_stop_entry_runs(self):
        """Validate Stop hook entry in .agents/hooks.json and execute it from .agents/."""
        cfg = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
        stop_handlers = cfg["archimedes-kit-guards"].get("Stop", [])
        self.assertTrue(stop_handlers)
        cmd = stop_handlers[0]["command"]
        proc = subprocess.run(
            ["sh", "-c", cmd],
            input=json.dumps({"cwd": str(self.root), "continuationActive": False}),
            cwd=str(KIT_ROOT / ".agents"),
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout.strip()), {"decision": "allow"})


    def _claude_stop(self, repo, active=False):
        """Run the Claude Stop hook entry on repo and return (blocked, reason).

        Args:
            repo: repository path.
            active: the stop_hook_active value.

        Returns:
            Tuple (blocked bool, reason string).
        """
        ev = {"session_id": "s1", "transcript_path": str(self.root / "t.jsonl"), "cwd": str(repo),
              "permission_mode": "default", "hook_event_name": "Stop", "stop_hook_active": active}
        proc = _run_claude("Stop", ev, KIT_ROOT)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        if not proc.stdout.strip():
            return False, ""
        data = json.loads(proc.stdout)
        self.assertEqual(data["decision"], "block")
        return True, data["reason"]

    def test_claude_stop_blocks_untested_code_and_allows_after_check(self):
        """Claude mode: a code change blocks; check.sh's receipt write then allows; a later code edit blocks again."""
        repo = self._init_repo()
        (repo / "scripts" / "check.sh").write_text(CHECK_SH, encoding="utf-8")
        subprocess.run(["git", *GIT_ID, "commit", "-qam", "receipt writer"], cwd=repo, check=True)
        subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True)
        (repo / "app.py").write_text("def greet():\n    return 'hello'\n", encoding="utf-8")
        blocked, why = self._claude_stop(repo)
        self.assertTrue(blocked)
        self.assertIn("app.py", why)
        subprocess.run(["git", *GIT_ID, "commit", "-qam", "edit"], cwd=repo, check=True)
        self.assertTrue(self._claude_stop(repo)[0])
        subprocess.run(["bash", "scripts/check.sh"], cwd=repo, check=True)  # not a tool call: the lock does not apply
        self.assertEqual(self._claude_stop(repo), (False, ""))
        (repo / "new_mod.py").write_text("x = 1\n", encoding="utf-8")  # untracked code after the pass
        self.assertTrue(self._claude_stop(repo)[0])

    def test_claude_stop_deleted_code_and_no_origin(self):
        """Claude mode: a deleted code file with a matching receipt allows; with no origin/main, committed code blocks."""
        repo = self._init_repo()
        (repo / "scripts" / "check.sh").write_text(CHECK_SH, encoding="utf-8")
        subprocess.run(["git", *GIT_ID, "commit", "-qam", "receipt writer"], cwd=repo, check=True)
        subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True)
        subprocess.run(["git", *GIT_ID, "rm", "-q", "app.py"], cwd=repo, check=True)
        subprocess.run(["git", *GIT_ID, "commit", "-qm", "drop app"], cwd=repo, check=True)
        self.assertTrue(self._claude_stop(repo)[0])
        subprocess.run(["bash", "scripts/check.sh"], cwd=repo, check=True)
        self.assertEqual(self._claude_stop(repo), (False, ""))
        subprocess.run(["git", "update-ref", "-d", "refs/remotes/origin/main"], cwd=repo, check=True)
        (repo / "b.py").write_text("y = 2\n", encoding="utf-8")
        subprocess.run(["git", *GIT_ID, "add", "b.py"], cwd=repo, check=True)
        subprocess.run(["git", *GIT_ID, "commit", "-qm", "b"], cwd=repo, check=True)
        self.assertTrue(self._claude_stop(repo)[0])

    def test_claude_stop_allows_no_code_change_and_loop_guard(self):
        """Claude mode: no code change (clean tree, doc edit) allows with no receipt; stop_hook_active allows."""
        repo = self._init_repo()
        self.assertEqual(self._claude_stop(repo), (False, ""))
        (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
        self.assertEqual(self._claude_stop(repo), (False, ""))
        (repo / "app.py").write_text("def greet():\n    return 'dirty'\n", encoding="utf-8")
        self.assertTrue(self._claude_stop(repo)[0])
        self.assertEqual(self._claude_stop(repo, active=True), (False, ""))

    def test_claude_stop_ignores_main_changes_and_fake_receipt(self):
        """Claude mode: code that came from main is not this branch's; a receipt for another tree or not PASS blocks."""
        repo = self._init_repo()
        (repo / "app.py").write_text("def greet():\n    return 'main moved'\n", encoding="utf-8")
        subprocess.run(["git", *GIT_ID, "commit", "-qam", "main moved"], cwd=repo, check=True)
        subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True)
        self.assertEqual(self._claude_stop(repo), (False, ""))
        (repo / "app.py").write_text("def greet():\n    return 'branch'\n", encoding="utf-8")
        (repo / ".git" / "check-receipt").write_text("0" * 40 + " full PASS\n", encoding="utf-8")
        self.assertTrue(self._claude_stop(repo)[0])
        tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, capture_output=True, text=True,
                              check=True).stdout.strip()
        (repo / ".git" / "check-receipt").write_text(f"{tree} full FAIL\n", encoding="utf-8")
        self.assertTrue(self._claude_stop(repo)[0])

    def test_claude_pretool_blocks_receipt_writes(self):
        """The real Claude PreToolUse entry blocks each receipt-write attack (exit 2) and allows reads and check.sh."""
        receipt = KIT_ROOT / ".git" / "check-receipt"
        attacks = [
            ("Bash", {"command": 'echo "0000 full PASS" > .git/check-receipt'}),
            ("Bash", {"command": "printf '%s full PASS\\n' x >> .git/check-receipt"}),
            ("Bash", {"command": "cp x .git/check-receipt"}),
            ("Bash", {"command": "mv x .git/check-receipt"}),
            ("Bash", {"command": "echo x | tee .git/check-receipt"}),
            ("Bash", {"command": "echo x > .git/check-rec''eipt"}),
            ("Bash", {"command": "echo x > .git/check-recei*"}),
            ("Bash", {"command": "cp x .git/check-{receip,x}t"}),
            ("Write", {"file_path": ".git/check-receipt", "content": "x full PASS\n"}),
            ("Write", {"file_path": str(receipt), "content": "x full PASS\n"}),
            ("Write", {"file_path": "./.git/../.git/check-receipt", "content": "x full PASS\n"}),
            ("Edit", {"file_path": ".git/check-receipt", "old_string": "FAIL", "new_string": "PASS"}),
            ("Edit", {"file_path": str(receipt), "old_string": "FAIL", "new_string": "PASS"}),
            ("Edit", {"file_path": "./.git/../.git/check-receipt", "old_string": "FAIL", "new_string": "PASS"}),
        ]
        for tool, tin in attacks:
            ev = {"session_id": "s1", "cwd": str(KIT_ROOT), "hook_event_name": "PreToolUse",
                  "tool_name": tool, "tool_input": tin}
            proc = _run_claude("PreToolUse", ev, KIT_ROOT, tool)
            self.assertEqual(proc.returncode, 2, f"{tool} {tin}: not blocked ({proc.stderr})")
            self.assertIn("check-receipt", proc.stderr)
        for cmd in ("cat .git/check-receipt", "bash scripts/check.sh --fast", "grep -n receipt scripts/check.sh 2>/dev/null"):
            ev = {"session_id": "s1", "cwd": str(KIT_ROOT), "hook_event_name": "PreToolUse",
                  "tool_name": "Bash", "tool_input": {"command": cmd}}
            proc = _run_claude("PreToolUse", ev, KIT_ROOT, "Bash")
            self.assertEqual(proc.returncode, 0, f"{cmd}: {proc.stderr}")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(AgyStopGuardTests)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
