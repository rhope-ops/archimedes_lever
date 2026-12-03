#!/usr/bin/env python3
"""Claude Code PreToolUse hook for the SendUserFile tool: block a text file that is a UI preview or mockup.

Why: a UI preview was sent to the Administrator as a .txt text render, not as an Artifact (HTML page). A preview is a page
that the orchestrator builds and publishes with the Artifact tool; a text render is no preview.

Input: the hook JSON on stdin (tool_input.files is a list of file paths).
Output: exit 0 to allow. Exit 2 with the stderr message "A preview or mockup goes to the Administrator as an Artifact (HTML
page), not a text file: <path>. Build the page and publish it with the Artifact tool (where-to-save)." to block.
Blocked: a .txt, .md or .log file that exists and (a) has "preview" or "mockup" in its file name (any case), or (b) has 3 or
more lines with a box-drawing or block character (U+2500 to U+259F: a text drawing of a screen).
Every error allows the file (bad JSON, a missing file, a file that cannot be read): the settings entry has no "|| exit 2"
and runs only when this file exists, so a project without the script is not blocked. An error that stops the check
prints one stderr line ("preview guard: error <class>; allowed"), and the settings entry prints one when the file is
missing, so a broken or absent guard is visible. It imports nothing from the kit.
Run:        python3 scripts/preview_guard.py < hook.json
Self-test:  python3 scripts/preview_guard_test.py
Standard library only.
Prevents: a UI preview sent to the Administrator as a text file, which cannot show the design
Network: none.
Writes: none (stderr only).
Credentials: none.
"""
import json
import os
import re
import sys

TEXT_EXTENSIONS = (".txt", ".md", ".log")  # the files that can hold a text render
NAME_WORDS = re.compile(r"preview|mockup", re.IGNORECASE)  # a name that says the file is a preview
DRAWING = re.compile("[─-▟]")  # box-drawing and block characters
DRAWING_LINES = 3  # this many lines with such a character make a text drawing
READ_LIMIT = 2_000_000  # bytes read from a file


def is_text_preview(path):
    """True when the file is a text preview: see the module text.

    Args:
        path: a file path (text).
    Returns:
        True or False; False for a file that does not exist or cannot be read.
    """
    if not path.lower().endswith(TEXT_EXTENSIONS) or not os.path.isfile(path):
        return False
    if NAME_WORDS.search(os.path.basename(path)):
        return True
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read(READ_LIMIT).split("\n")
    return sum(1 for line in lines if DRAWING.search(line)) >= DRAWING_LINES


def blocked_paths(hook):
    """The paths of the hook's files that are text previews.

    Args:
        hook: the parsed hook JSON (any value).
    Returns:
        A list of paths; empty when the call has no usable files list.
    """
    tool_input = hook.get("tool_input") if isinstance(hook, dict) else None
    files = tool_input.get("files") if isinstance(tool_input, dict) else None
    found = []
    for path in files if isinstance(files, list) else []:
        try:
            if isinstance(path, str) and is_text_preview(path):
                found.append(path)
        except OSError:
            continue
    return found


def main(stdin):
    """Read the hook JSON and decide.

    Args:
        stdin: the text stream with the hook JSON.
    Returns:
        The exit code: 2 (with the message on stderr) for a text preview, else 0 (also on any error).
    """
    try:
        found = blocked_paths(json.load(stdin))
    except Exception as e:  # any error allows the call; one stderr line makes a broken guard visible (KIT-08)
        print("preview guard: error " + type(e).__name__ + "; allowed", file=sys.stderr)
        return 0
    for path in found:
        print("A preview or mockup goes to the Administrator as an Artifact (HTML page), not a text file: " + path
              + ". Build the page and publish it with the Artifact tool (where-to-save).", file=sys.stderr)
    return 2 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.stdin))
