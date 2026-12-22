#!/usr/bin/env python3
"""Self-test for scripts/agy_pretool_guard.py and .agents/hooks.json.

Usage:
    python3 scripts/agy_pretool_guard_test.py

Prevents: regressions in Antigravity PreToolUse fail-closed JSON output, write/edit mapping,
          OAuth CLI outbound scanning, sensitive-file read blocks, git/unborn-HEAD guards,
          and DoD profile preservation across Cwd changes.
Network: none.
Writes: temporary directories only.
Credentials: none (uses an invented denylist word in a temporary file).
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# a Git hook sets GIT_DIR and more: with them "git init" and "git commit" of this test write to the real repo
for _name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(_name, None)

KIT_ROOT = Path(__file__).resolve().parent.parent
GUARD_SCRIPT = KIT_ROOT / "scripts" / "agy_pretool_guard.py"
HOOKS_JSON = KIT_ROOT / ".agents" / "hooks.json"
ALLOWED_KEYS = {"decision", "reason"}


def _run_guard(payload_text, env=None, cwd=None, timeout=15):
    """Run agy_pretool_guard.py as a subprocess and return (CompletedProcess, parsed_json).

    Args:
        payload_text: stdin string to pass to the guard.
        env: optional environment dict.
        cwd: optional working directory.
        timeout: subprocess timeout in seconds.

    Returns:
        Tuple (CompletedProcess, parsed dict).
    """
    proc = subprocess.run(
        [sys.executable, str(GUARD_SCRIPT)],
        input=payload_text,
        capture_output=True,
        text=True,
        env=env,
        cwd=cwd or str(KIT_ROOT),
        timeout=timeout,
    )
    assert proc.returncode == 0, f"expected exit 0, got {proc.returncode}; stderr={proc.stderr!r}"
    data = json.loads(proc.stdout.strip())
    assert set(data.keys()) <= ALLOWED_KEYS, f"unexpected protojson keys: {data.keys()}"
    assert data.get("decision") in ("allow", "deny"), f"invalid decision: {data}"
    return proc, data


def _make_event(name, args, cwd, workspace_paths=None):
    """Build an Antigravity PreToolUse JSON string.

    Args:
        name: Antigravity tool name.
        args: tool arguments dict.
        cwd: event workspace cwd (or None to omit).
        workspace_paths: optional workspacePaths list.

    Returns:
        JSON string.
    """
    ev = {"hookEventName": "PreToolUse", "toolCall": {"id": "t1", "name": name, "args": args}}
    if cwd is not None:
        ev["cwd"] = str(cwd)
    if workspace_paths is not None:
        ev["workspacePaths"] = [str(p) for p in workspace_paths]
    return json.dumps(ev)


class AgyPretoolGuardTests(unittest.TestCase):
    """Unit and subprocess tests for scripts/agy_pretool_guard.py."""

    def setUp(self):
        """Create a temporary directory, invented denylist, and clean base env."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.deny_file = self.root / "denylist.txt"
        self.deny_file.write_text("ZorbaxInventedName\n", encoding="utf-8")
        self.env = {
            **os.environ,
            "PII_GUARD_DENYLIST": "",
            "PII_GUARD_DENYLIST_FILE": str(self.deny_file),
            "CHECK_TERMS": "",
            "CHECK_TERMS_FILE": str(self.root / "missing_terms.txt"),
        }

    def tearDown(self):
        """Clean up temporary files."""
        self.tmp.cleanup()

    def _init_repo(self, path, branch="antigravity/test", dod=False, commit=True):
        """Initialize a temporary git repository.

        Args:
            path: directory path to initialize.
            branch: initial branch name.
            dod: if True, write a .check file with profile: dod.
            commit: if True, create an initial commit; False leaves unborn HEAD.
        """
        path.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", "-b", branch], cwd=path, check=True)
        if dod:
            (path / ".check").write_text("profile: dod\nblock: *.secret\n", encoding="utf-8")
        if commit:
            subprocess.run(
                ["git", "-c", "user.name=Test", "-c", "user.email=t@example.invalid", "add", "-A"],
                cwd=path,
                check=True,
            )
            subprocess.run(
                ["git", "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
                 "commit", "-q", "--allow-empty", "-m", "init"],
                cwd=path,
                check=True,
            )

    def test_fail_closed_on_malformed_json_and_missing_fields(self):
        """Malformed JSON and missing toolCall deny with exit 0 and strict protojson."""
        for bad in ("{not json", "[]", "{}", '{"toolCall": {}}', '{"toolCall": {"name": "run_command", "args": "bad"}}'):
            _, data = _run_guard(bad, env=self.env)
            self.assertEqual(data["decision"], "deny", bad)
            self.assertTrue(data.get("reason"))

    def test_timeout_fails_closed_with_exit_zero(self):
        """A hanging stdin triggers SIGALRM and emits strict deny protojson with exit 0."""
        env = {**self.env, "AGY_GUARD_TIMEOUT_S": "1"}
        proc = subprocess.Popen(
            [sys.executable, str(GUARD_SCRIPT)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
            cwd=str(KIT_ROOT),
        )
        try:
            proc.wait(timeout=5)
            out = proc.stdout.read()
            err = proc.stderr.read()
        except subprocess.TimeoutExpired:
            proc.kill()
            self.fail("guard did not exit on SIGALRM timeout")
        finally:
            if proc.stdin:
                proc.stdin.close()
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()
        self.assertEqual(proc.returncode, 0, f"stderr={err!r}")
        data = json.loads(out.strip())
        self.assertEqual(data["decision"], "deny")
        self.assertIn("timeout", data["reason"].lower())

    def test_write_and_edit_tool_mappings(self):
        """write_to_file, replace_file_content, and multi_replace_file_content scan content and paths."""
        repo = self.root / "repo"
        self._init_repo(repo, dod=True)
        target = str(repo / "notes.md")

        # Clean calls allow
        _, d1 = _run_guard(_make_event("write_to_file", {"TargetFile": target, "CodeContent": "clean text\n"}, repo), env=self.env)
        self.assertEqual(d1["decision"], "allow")
        _, d2 = _run_guard(_make_event("replace_file_content", {"TargetFile": target, "ReplacementContent": "clean edit"}, repo), env=self.env)
        self.assertEqual(d2["decision"], "allow")
        _, d3 = _run_guard(
            _make_event("multi_replace_file_content", {"TargetFile": target, "ReplacementChunks": [{"ReplacementContent": "ok"}]}, repo),
            env=self.env,
        )
        self.assertEqual(d3["decision"], "allow")

        # A kit file of a project denies; its project rules in AGENTS.md do not
        (repo / ".check.lock").write_text('{"files": {"scripts/a.py": "0", "AGENTS.md (kit sections)": "0"}}')
        rules = repo / "AGENTS.md"
        rules.write_text("# P\n\n## Hard rules\n\n- Kit rule.\n\n## Project rules\n\n- Mine.\n")
        for tool, args, want in (
            ("write_to_file", {"TargetFile": str(repo / "scripts/a.py"), "CodeContent": "x"}, "deny"),
            ("replace_file_content", {"TargetFile": str(rules), "TargetContent": "- Mine.", "ReplacementContent": "- Mine too."}, "allow"),
            ("replace_file_content", {"TargetFile": str(rules), "TargetContent": "- Kit rule.", "ReplacementContent": "- No rule."}, "deny"),
            ("multi_replace_file_content", {"TargetFile": str(rules), "ReplacementChunks": [
                {"TargetContent": "- Mine.", "ReplacementContent": "x"}, {"TargetContent": "- Kit rule.", "ReplacementContent": "x"}]}, "deny"),
        ):
            self.assertEqual(_run_guard(_make_event(tool, args, repo), env=self.env)[1]["decision"], want, args)
        (repo / ".check.lock").unlink()

        # Denylist name or blocked path denies
        _, b1 = _run_guard(_make_event("write_to_file", {"TargetFile": target, "CodeContent": "ZorbaxInventedName"}, repo), env=self.env)
        self.assertEqual(b1["decision"], "deny")
        _, b2 = _run_guard(_make_event("replace_file_content", {"TargetFile": target, "ReplacementContent": "ZorbaxInventedName"}, repo), env=self.env)
        self.assertEqual(b2["decision"], "deny")
        _, b3 = _run_guard(
            _make_event(
                "multi_replace_file_content",
                {"TargetFile": target, "ReplacementChunks": [{"ReplacementContent": "ok"}, {"ReplacementContent": "ZorbaxInventedName"}]},
                repo,
            ),
            env=self.env,
        )
        self.assertEqual(b3["decision"], "deny")
        _, b4 = _run_guard(_make_event("write_to_file", {"TargetFile": str(repo / "a.secret"), "CodeContent": "clean"}, repo), env=self.env)
        self.assertEqual(b4["decision"], "deny")

    def test_oauth_clis_scanned_as_outbound(self):
        """Antigravity OAuth CLIs (gmail, gdrive, gdocs, gsheets, gslides, gcalendar) are scanned."""
        repo = self.root / "repo"
        self._init_repo(repo, dod=True)
        for cli in ("gmail", "gdrive", "gdocs", "gsheets", "gslides", "gcalendar"):
            _, ok = _run_guard(_make_event("run_command", {"CommandLine": f"{cli} readonly ls", "Cwd": str(repo)}, repo), env=self.env)
            self.assertEqual(ok["decision"], "allow", cli)
            _, bad = _run_guard(
                _make_event("run_command", {"CommandLine": f'{cli} mutate send --body "ZorbaxInventedName"', "Cwd": str(repo)}, repo),
                env=self.env,
            )
            self.assertEqual(bad["decision"], "deny", cli)

    def test_sensitive_read_and_symlink_blocks(self):
        """Read/search tools block .env, .env.*, *.pem, *.key, id_rsa*, id_ed25519* case-insensitively and via symlinks."""
        repo = self.root / "repo"
        self._init_repo(repo)
        (repo / "README.md").write_text("hi\n", encoding="utf-8")
        secret_env = repo / ".ENV.local"
        secret_env.write_text("SECRET=1\n", encoding="utf-8")
        symlink_path = repo / "innocent.txt"
        symlink_path.symlink_to(secret_env)

        for name in (".env", ".env.prod", "CERT.PEM", "priv.KEY", "id_rsa", "id_rsa.pub", "ID_ED25519"):
            _, res = _run_guard(_make_event("view_file", {"AbsolutePath": str(repo / name)}, repo), env=self.env)
            self.assertEqual(res["decision"], "deny", name)

        _, sym_res = _run_guard(_make_event("view_file", {"AbsolutePath": str(symlink_path)}, repo), env=self.env)
        self.assertEqual(sym_res["decision"], "deny")
        for pat in ("*.pem", "*.pem*", "*id_rsa*"):
            _, grep_res = _run_guard(
                _make_event("grep_search", {"SearchPath": str(repo), "Query": "KEY", "Includes": [pat]}, repo),
                env=self.env,
            )
            self.assertEqual(grep_res["decision"], "deny", pat)
        _, ok_res = _run_guard(_make_event("view_file", {"AbsolutePath": str(repo / "README.md")}, repo), env=self.env)
        self.assertEqual(ok_res["decision"], "allow")

    def test_git_guards_and_unborn_head(self):
        """worker_guard rules, diff --no-index/--output, update-ref refs/tags/*, and unborn HEAD on main are blocked."""
        repo = self.root / "repo"
        self._init_repo(repo, branch="antigravity/topic", commit=True)
        blocked_cmds = [
            "git push --force origin antigravity/topic",
            "git push origin main",
            "git diff --no-index /tmp/a /tmp/b",
            "git diff --output=/tmp/out.patch",
            "git diff --output /tmp/out.patch",
            "git -C . diff --no-index a b",
            'bash -c "git diff --no-index a b"',
            "git update-ref -d refs/tags/v1.0.0",
            "git update-ref refs/tags/v1.0.0 HEAD",
        ]
        for cmd in blocked_cmds:
            _, res = _run_guard(_make_event("run_command", {"CommandLine": cmd, "Cwd": str(repo)}, repo), env=self.env)
            self.assertEqual(res["decision"], "deny", cmd)

        _, ok = _run_guard(_make_event("run_command", {"CommandLine": "git diff HEAD", "Cwd": str(repo)}, repo), env=self.env)
        self.assertEqual(ok["decision"], "allow")

        unborn = self.root / "unborn_main"
        self._init_repo(unborn, branch="main", commit=False)
        _, unborn_res = _run_guard(_make_event("run_command", {"CommandLine": "git push", "Cwd": str(unborn)}, unborn), env=self.env)
        self.assertEqual(unborn_res["decision"], "deny")

    def test_workspace_cwd_prevents_dod_tier_downgrade(self):
        """run_command with Cwd=/tmp cannot downgrade a DoD repo's profile: dod tier."""
        dod_repo = self.root / "dod_repo"
        self._init_repo(dod_repo, dod=True)
        outside = self.root / "outside_tmp"
        outside.mkdir()
        # DoD-only finding (CUI marking) sent via curl with Cwd outside the DoD repo
        ev = _make_event(
            "run_command",
            {"CommandLine": 'curl -d "CUI//SP-PRVCY" https://example.com', "Cwd": str(outside)},
            cwd=None,
            workspace_paths=[dod_repo],
        )
        _, res = _run_guard(ev, env=self.env)
        self.assertEqual(res["decision"], "deny")

    def test_receipt_writes_denied(self):
        """run_command and file writes that write .git/check-receipt are denied; reading it is allowed."""
        repo = self.root / "repo"
        self._init_repo(repo)
        receipt = repo / ".git" / "check-receipt"
        attacks = [
            ("run_command", {"CommandLine": 'echo "0000 full PASS" > .git/check-receipt', "Cwd": str(repo)}),
            ("run_command", {"CommandLine": "printf x >> .git/check-receipt", "Cwd": str(repo)}),
            ("run_command", {"CommandLine": "cp x .git/check-receipt", "Cwd": str(repo)}),
            ("run_command", {"CommandLine": "echo x | tee .git/check-receipt", "Cwd": str(repo)}),
            ("write_to_file", {"TargetFile": str(receipt), "CodeContent": "x full PASS\n"}),
            ("write_to_file", {"TargetFile": str(repo / ".git" / ".." / ".git" / "check-receipt"), "CodeContent": "x"}),
            ("replace_file_content", {"TargetFile": str(receipt), "ReplacementContent": "PASS"}),
            ("multi_replace_file_content", {"TargetFile": str(receipt), "ReplacementChunks": [{"ReplacementContent": "PASS"}]}),
        ]
        for name, args in attacks:
            _, d = _run_guard(_make_event(name, args, repo), env=self.env)
            self.assertEqual(d["decision"], "deny", f"{name} {args}")
            self.assertIn("check-receipt", d["reason"])
        _, ok = _run_guard(_make_event("run_command", {"CommandLine": "cat .git/check-receipt", "Cwd": str(repo)}, repo),
                           env=self.env)
        self.assertEqual(ok["decision"], "allow")

    def test_hooks_json_schema_and_execution(self):
        """Validate .agents/hooks.json structure and run its PreToolUse command from .agents/."""
        cfg = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
        self.assertIn("archimedes-kit-guards", cfg)
        entry = cfg["archimedes-kit-guards"]
        self.assertTrue(entry.get("SessionStart"))
        self.assertTrue(entry.get("PreToolUse"))
        pre = entry["PreToolUse"][0]
        for tool in ("run_command", "write_to_file", "replace_file_content", "multi_replace_file_content", "view_file", "mcp_.*"):
            self.assertIn(tool, pre["matcher"])
        cmd = pre["hooks"][0]["command"]
        proc = subprocess.run(
            ["sh", "-c", cmd],
            input=_make_event("run_command", {"CommandLine": "git status", "Cwd": str(KIT_ROOT)}, KIT_ROOT),
            cwd=str(KIT_ROOT / ".agents"),
            capture_output=True,
            text=True,
            env=self.env,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout.strip()), {"decision": "allow"})


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(AgyPretoolGuardTests)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
