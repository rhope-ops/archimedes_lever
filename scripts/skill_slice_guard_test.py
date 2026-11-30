#!/usr/bin/env python3
"""Self-test of scripts/skill_slice_guard.py: run the hook as Claude Code does (JSON on stdin) on sample commands.

Run: python3 scripts/skill_slice_guard_test.py
Input: none. Output: the unittest result; the exit code is 0 when every case passes.
Prevents: a guard that blocks a command it should allow, or allows a slice of a SKILL.md it should block
Network: none.
Writes: none.
Credentials: none.
"""
import json
import os
import subprocess
import sys
import unittest

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skill_slice_guard.py")


def run_hook(payload):
    """Run the guard with a payload (a dict, dumped as JSON, or raw text); return (exit code, stderr)."""
    text = payload if isinstance(payload, str) else json.dumps(payload)
    r = subprocess.run([sys.executable, GUARD], input=text, capture_output=True, text=True)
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

    def test_bad_input_is_allowed(self):
        """Input that is not a Bash call or not JSON never blocks."""
        for payload in ("not json", "[]", {"tool_input": {}}, {"tool_input": {"command": 5}}, {"tool_input": []}):
            self.assertEqual(run_hook(payload), (0, ""), payload)


if __name__ == "__main__":
    unittest.main()
