#!/usr/bin/env python3
"""Claude Code PreToolUse hook for the Bash tool: block a shell command that reads part of a SKILL.md.

Why: a skill read in slices (grep, sed, head, tail, cat or awk on its SKILL.md) misses steps; half of the skill loads in
one week were such slices. The agent must load the whole skill with the Skill tool (AGENTS.md "Skills").

Input: the hook JSON on stdin (tool_input.command is the shell command).
Output: exit 0 to allow. Exit 2 with the stderr message "Load the skill with the Skill tool, not a shell slice: <name>."
to block. Every error allows the command (JSON it cannot read, a command it does not know): the settings entry has no
"|| exit 2" and runs only when this file exists, so a project without the script is not blocked. An error prints one
stderr line ("skill slice guard: error <class>; allowed"), and the settings entry prints one when the file is missing.
It imports nothing from the kit: a project gets this file by sync and has no token_log.py. The slice rule here is
sliced_skills(); scripts/token_log.py keeps an equal copy (a case of its self-test compares them) that counts slices
in the session log. A command that starts with git, and a simple command that writes (sed -i, > or >>, << here-document),
are not slices.
Run:        python3 scripts/skill_slice_guard.py < hook.json
Self-test:  python3 scripts/skill_slice_guard_test.py
Standard library only.
Prevents: a skill read in shell slices that miss steps, because the full file is never loaded
Network: none.
Writes: none (stderr only).
Credentials: none.
"""
import json
import os
import re
import sys

SKILL_PATH = re.compile(r"(?:^|(?<=[/\s\"']))skills/([A-Za-z0-9_.-]+)/SKILL\.md")
SLICE_COMMANDS = ("grep", "sed", "head", "tail", "cat", "awk")  # shell commands that read part of a file
SIMPLE_COMMANDS = re.compile(r";|&&|\|\||\||\n")  # the split between simple commands
ENV_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")  # NAME=value before the command word
SHELL_WORDS = ("do", "then", "else", "if", "while", "!", "(", "{", "time", "sudo")  # words before the command word
REDIRECT = re.compile(r"(?<![0-9&])>>?(?!&)|<<")  # an output redirect or a here-document: the command writes
IN_PLACE = re.compile(r"(?:^|\s)(?:-i\S*|--in-place\S*)(?:\s|$)")  # sed -i: a write only when the command word is sed
HEREDOC = re.compile(r"(?<!<)<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")  # <<WORD, <<'WORD', <<"WORD", <<-WORD


def command_word(part):
    """The command word of a simple command: the first word after env assignments and shell words, or "".

    Args:
        part: one simple command (text).
    Returns:
        The word's base name, or "".
    """
    words = part.split()
    while words and (words[0] in SHELL_WORDS or ENV_ASSIGNMENT.match(words[0])):
        words.pop(0)
    return os.path.basename(words[0]) if words else ""


def without_heredocs(command):
    """The command with the body of each here-document taken out (from the line after <<WORD to the line that is WORD;
    an open here-document runs to the end). The line with <<WORD stays: a body is text, not commands.

    Args:
        command: the shell command text.
    Returns:
        The command text, without the bodies.
    """
    kept, end = [], None
    for line in command.split("\n"):
        if end is not None:
            end = None if line.strip() == end else end
            continue
        kept.append(line)
        found = HEREDOC.search(line)
        end = found.group(2) if found else None
    return "\n".join(kept)


def is_write(part):
    """True when one simple command writes: an output redirect, a here-document, or sed with -i or --in-place.

    Args:
        part: one simple command (text).
    Returns:
        True or False.
    """
    return bool(REDIRECT.search(part)) or (command_word(part) == "sed" and bool(IN_PLACE.search(part)))


def sliced_skills(command):
    """The skills whose SKILL.md a shell command reads with grep, sed, head, tail, cat or awk. The command word and
    the path must be in the same simple command (split on ; && || | and new lines); here-document bodies are not
    commands. A simple command that writes (is_write) or whose command word is not a slice command (git, for one)
    gives nothing; the other simple commands of the same line still count.

    Args:
        command: the shell command text.
    Returns:
        A sorted list of skill names, each one time.
    """
    names = set()
    for part in SIMPLE_COMMANDS.split(without_heredocs(command)):
        if command_word(part) in SLICE_COMMANDS and not is_write(part):
            names.update(SKILL_PATH.findall(part))
    return sorted(names)


def blocked_names(hook):
    """The names of the skills that the hook's shell command reads in slices.

    Args:
        hook: the parsed hook JSON (any value).
    Returns:
        A sorted list of skill names; empty when the call is not a shell command or reads no SKILL.md in slices.
    """
    tool_input = hook.get("tool_input") if isinstance(hook, dict) else None
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    return sliced_skills(command) if isinstance(command, str) else []


def main(stdin):
    """Read the hook JSON and decide.

    Args:
        stdin: the text stream with the hook JSON.
    Returns:
        The exit code: 2 (with the message on stderr) for a slice of a SKILL.md, else 0 (also on any error).
    """
    try:
        names = blocked_names(json.load(stdin))
    except Exception as e:  # any error allows the call; one stderr line makes a broken guard visible (KIT-08)
        print("skill slice guard: error " + type(e).__name__ + "; allowed", file=sys.stderr)
        return 0
    if names:
        print("Load the skill with the Skill tool, not a shell slice: " + ", ".join(names) + ".", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.stdin))
