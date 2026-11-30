#!/usr/bin/env python3
"""Claude Code PreToolUse hook for the Bash tool: block a shell command that reads part of a SKILL.md.

Why: a skill read in slices (grep, sed, head, tail, cat or awk on its SKILL.md) misses steps; half of the skill loads in
one week were such slices. The agent must load the whole skill with the Skill tool (AGENTS.md "Skills").

Input: the hook JSON on stdin (tool_input.command is the shell command).
Output: exit 0 to allow. Exit 2 with the stderr message "Load the skill with the Skill tool, not a shell slice: <name>."
to block. The hook never fails on bad input: JSON it cannot read, or a command it does not know, is allowed (the
settings entry turns any other exit code into a block, so a crash here would stop every shell command).
The slice rule is one home: sliced_skills() in scripts/token_log.py (it is also what the session log counts as a slice).
Run:        python3 scripts/skill_slice_guard.py < hook.json
Self-test:  python3 scripts/skill_slice_guard_test.py
Standard library only.
Prevents: a skill read in shell slices that miss steps, because the full file is never loaded
Network: none.
Writes: none (stderr only).
Credentials: none.
"""
import json
import sys

import token_log  # scripts/token_log.py, next to this file: the one home of the slice rule


def blocked_names(hook):
    """The names of the skills that the hook's shell command reads in slices.

    Args:
        hook: the parsed hook JSON (any value).
    Returns:
        A sorted list of skill names; empty when the call is not a shell command or reads no SKILL.md in slices.
    """
    tool_input = hook.get("tool_input") if isinstance(hook, dict) else None
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    return token_log.sliced_skills(command) if isinstance(command, str) else []


def main(stdin):
    """Read the hook JSON and decide.

    Args:
        stdin: the text stream with the hook JSON.
    Returns:
        The exit code: 2 (with the message on stderr) for a slice of a SKILL.md, else 0.
    """
    try:
        names = blocked_names(json.load(stdin))
    except ValueError:
        return 0
    if names:
        print("Load the skill with the Skill tool, not a shell slice: " + ", ".join(names) + ".", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.stdin))
