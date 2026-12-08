#!/usr/bin/env python3
"""Self-test of scripts/skill_slice_guard.py: run the hook as Claude Code does (JSON on stdin) on sample commands.

Run: python3 scripts/skill_slice_guard_test.py
Input: none. Output: unittest results (exit 0 when every case passes).
Prevents: a guard that blocks a command it should allow, or allows a slice of a SKILL.md it should block
Network: none.
Writes: none.
Credentials: none.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skill_slice_guard.py")


def run_hook(payload):
    """Run the skill-slice guard with a JSON/text payload; return (exit code, stderr)."""
    text = payload if isinstance(payload, str) else json.dumps(payload)
    r = subprocess.run(
        [sys.executable, GUARD], input=text, capture_output=True, text=True
    )
    return r.returncode, r.stderr


def bash(command):
    """The hook JSON of one Bash call."""
    return {"tool_name": "Bash", "tool_input": {"command": command}}


class SkillSliceGuardTest(unittest.TestCase):
    """Block a shell slice of a SKILL.md; allow everything else."""

    def test_blocks_slices(self):
        """sed, grep and cat with a pipe on a SKILL.md exit 2 with the skill's name."""
        self.assertEqual(run_hook(bash("sed -n 1,40p .claude/skills/deliver/SKILL.md")),
                         (2, "Load the skill with the Skill tool, not a shell slice: deliver.\n"))
        self.assertEqual(run_hook(bash("grep x skills/a/SKILL.md")),
                         (2, "Load the skill with the Skill tool, not a shell slice: a.\n"))
        self.assertEqual(run_hook(bash("cat .claude/skills/handoff/SKILL.md | head")),
                         (2, "Load the skill with the Skill tool, not a shell slice: handoff.\n"))

    def test_allows_other_commands(self):
        """A command that only names the file, or names no SKILL.md, exits 0."""
        for command in ("git diff -- .claude/skills/deliver/SKILL.md", "ls .claude/skills", "python3 scripts/check.sh"):
            self.assertEqual(run_hook(bash(command)), (0, ""), command)

    def test_grep_flags_and_mixed_commands(self):
        """grep -i is no write; a git or write part does not hide a slice in another part."""
        for command in ("grep -i deliver .claude/skills/deliver/SKILL.md", "grep -in step .claude/skills/s/SKILL.md",
                        "grep -A5 -i x .claude/skills/h/SKILL.md | head",
                        "git status && sed -n 1,80p .claude/skills/deliver/SKILL.md",
                        "git log -1; cat .claude/skills/a/SKILL.md", "ls > out.txt; head skills/k/SKILL.md"):
            self.assertEqual(run_hook(bash(command))[0], 2, command)

    def test_here_document_bodies_are_not_commands(self):
        """Lines inside a here-document are text; a command after the closing word still counts."""
        for command in ("cat <<-END\nsed -n 1p skills/n/SKILL.md\n\tEND\nls", "cat <<\"X\" | head\nskills/p/SKILL.md\nX"):
            self.assertEqual(run_hook(bash(command))[0], 0, command)
        self.assertEqual(run_hook(bash("cat <<-END\nx\nEND\ncat skills/o/SKILL.md"))[0], 2)

    def test_writes_and_git_are_allowed(self):
        """A write to a SKILL.md and a git command that holds its path exit 0."""
        for command in ("cat > .claude/skills/x/SKILL.md <<EOF", "sed -i s/a/b/ .claude/skills/x/SKILL.md",
                        "cat skills/x/SKILL.md >> notes.txt", "git commit -m 'cat skills/x/SKILL.md'",
                        "git commit -m \"$(cat <<'EOF'\ngrep x skills/x/SKILL.md\nEOF\n)\""):
            self.assertEqual(run_hook(bash(command))[0], 0, command)
        self.assertEqual(run_hook(bash("grep x skills/x/SKILL.md 2>&1 | head"))[0], 2)  # 2>&1 is no file write

    def test_settings_command_in_a_project(self):
        """The settings command exits 0 in a project with no script, and runs the script when it is there."""
        # The hook is off in .claude/settings.json (the owner, 2026-12-08); a project that turns it on uses this command.
        command = ('f="$CLAUDE_PROJECT_DIR"/scripts/skill_slice_guard.py; [ -f "$f" ] || { echo "skill slice guard: scripts/skill_slice_guard.py '
                   'is missing, so the call is allowed (cached mode: run scripts/check.sh --kit-install)" >&2; exit 0; }; python3 "$f"')
        self.assertNotIn("exit 2", command)
        with tempfile.TemporaryDirectory() as project:
            def run(command_text, stderr=False):
                r = subprocess.run(["bash", "-c", command], input=json.dumps(bash(command_text)), text=True,
                                   capture_output=True, env={**os.environ, "CLAUDE_PROJECT_DIR": project})
                return (r.returncode, r.stderr) if stderr else r.returncode
            code, err = run("cat skills/a/SKILL.md", stderr=True)  # no script in the project: allowed, with one line
            self.assertEqual(code, 0)
            self.assertIn("missing", err)
            self.assertIn("scripts/check.sh --kit-install", err)
            os.makedirs(os.path.join(project, "scripts"))
            with open(GUARD, encoding="utf-8") as f, open(os.path.join(project, "scripts", "skill_slice_guard.py"), "w") as g:
                g.write(f.read())
            self.assertEqual(run("ls"), 0)
            self.assertEqual(run("cat skills/a/SKILL.md"), 2)

    def test_bad_input_is_allowed(self):
        """Input that is not a Bash call or not JSON never blocks."""
        self.assertEqual(run_hook("not json"), (0, "skill slice guard: error JSONDecodeError; allowed\n"))  # visible, not blocked
        for payload in ("[]", {"tool_input": {}}, {"tool_input": {"command": 5}}, {"tool_input": []}):
            self.assertEqual(run_hook(payload), (0, ""), payload)


if __name__ == "__main__":
    unittest.main()
