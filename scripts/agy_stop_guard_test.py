#!/usr/bin/env python3
"""Self-test for scripts/agy_stop_guard.py and Stop hook wiring in .agents/hooks.json.

Usage:
    python3 scripts/agy_stop_guard_test.py

Prevents: regressions in Stop receipt gating and continuationActive anti-loop.
Network: none.
Writes: temporary directories only.
Credentials: none.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parent.parent
GUARD_SCRIPT = KIT_ROOT / "scripts" / "agy_stop_guard.py"
HOOKS_JSON = KIT_ROOT / ".agents" / "hooks.json"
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


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(AgyStopGuardTests)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
